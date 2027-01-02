from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class PashuInvoice(models.Model):
    _name = 'pashumitra.invoice'
    _description = 'Clinic Bill & GST Invoice'
    _order = 'invoice_date desc, id desc'

    name = fields.Char(
        string='Bill #',
        required=True,
        readonly=True,
        copy=False,
        default='New',
    )
    owner_id = fields.Many2one(
        'res.partner',
        string='Pet Parent',
        required=True,
        ondelete='restrict',
    )
    invoice_date = fields.Date(
        string='Bill Date',
        default=fields.Date.context_today,
        required=True,
    )
    service_category = fields.Selection(
        [
            ('consultation', 'Vet Consultation'),
            ('puppy_pack', 'Puppy Starter Pack (₹4,500)'),
            ('grooming', 'Full Grooming Session (₹1,500)'),
            ('boarding', 'Pet Boarding (₹900/night)'),
            ('wellness', 'Annual Wellness Plan (₹8,000)'),
            ('pharmacy', 'Pharmacy Only'),
        ],
        string='Primary Service',
        required=True,
        default='consultation',
    )
    medical_amount = fields.Float(string='Medical / Vet Fees (₹)', default=0.0)
    pharmacy_product_id = fields.Many2one(
        'product.template',
        string='Pharmacy / Food Item',
        ondelete='restrict',
    )
    pharmacy_qty = fields.Integer(string='Qty', default=0)
    pharmacy_amount = fields.Float(
        string='Pharmacy Subtotal (₹)',
        compute='_compute_totals',
        store=True,
    )
    grooming_boarding_amount = fields.Float(
        string='Grooming / Boarding (₹)',
        default=0.0,
    )
    discount_amount = fields.Float(
        string='Wellness Discount (10% Pharmacy)',
        compute='_compute_totals',
        store=True,
    )
    gst_amount = fields.Float(
        string='GST (18%)',
        compute='_compute_totals',
        store=True,
    )
    total_amount = fields.Float(
        string='Grand Total (₹)',
        compute='_compute_totals',
        store=True,
    )
    amount_paid = fields.Float(string='Amount Paid (₹)', default=0.0)
    balance_due = fields.Float(
        string='Balance Due (₹)',
        compute='_compute_totals',
        store=True,
    )
    payment_mode = fields.Selection(
        [('cash', 'Cash'), ('card', 'Card'), ('upi', 'UPI')],
        string='Payment Mode',
        default='upi',
    )
    state = fields.Selection(
        [('draft', 'Draft'), ('confirmed', 'Confirmed'), ('paid', 'Paid')],
        string='Status',
        default='draft',
        required=True,
        copy=False,
    )
    stock_deducted = fields.Boolean(
        string='Stock Deducted',
        default=False,
        readonly=True,
        copy=False,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'pashumitra.invoice'
                ) or 'INV/NEW'
        return super().create(vals_list)

    @api.onchange('service_category')
    def _onchange_service_category(self):
        if self.service_category == 'consultation':
            self.medical_amount = 500.0
            self.grooming_boarding_amount = 0.0
        elif self.service_category == 'puppy_pack':
            self.medical_amount = 4500.0
            self.grooming_boarding_amount = 0.0
        elif self.service_category == 'wellness':
            self.medical_amount = 8000.0
            self.grooming_boarding_amount = 0.0
        elif self.service_category == 'grooming':
            self.medical_amount = 0.0
            self.grooming_boarding_amount = 1500.0
        elif self.service_category in ('boarding', 'pharmacy'):
            self.medical_amount = 0.0
            self.grooming_boarding_amount = 0.0

    @api.depends(
        'medical_amount',
        'pharmacy_product_id',
        'pharmacy_product_id.list_price',
        'pharmacy_qty',
        'grooming_boarding_amount',
        'owner_id',
        'owner_id.has_wellness_plan',
        'amount_paid',
    )
    def _compute_totals(self):
        for rec in self:
            pharmacy_subtotal = (
                rec.pharmacy_product_id.list_price * rec.pharmacy_qty
                if rec.pharmacy_product_id else 0.0
            )
            has_plan = bool(rec.owner_id.has_wellness_plan)
            discount = pharmacy_subtotal * 0.10 if has_plan else 0.0
            taxable = (
                rec.medical_amount
                + pharmacy_subtotal
                - discount
                + rec.grooming_boarding_amount
            )
            rec.pharmacy_amount = pharmacy_subtotal
            rec.discount_amount = round(discount, 2)
            rec.gst_amount = round(taxable * 0.18, 2)
            rec.total_amount = round(taxable + rec.gst_amount, 2)
            rec.balance_due = round(
                max(rec.total_amount - rec.amount_paid, 0.0), 2
            )

    @api.constrains(
        'medical_amount',
        'grooming_boarding_amount',
        'pharmacy_qty',
        'amount_paid',
    )
    def _check_positive_values(self):
        for rec in self:
            if min(
                rec.medical_amount,
                rec.grooming_boarding_amount,
                rec.pharmacy_qty,
                rec.amount_paid,
            ) < 0:
                raise ValidationError(
                    'Amounts and quantities cannot be negative.'
                )
            if rec.amount_paid > rec.total_amount:
                raise ValidationError(
                    'Amount paid cannot exceed the invoice total.'
                )

    @api.constrains('pharmacy_product_id', 'pharmacy_qty')
    def _check_pharmacy_item(self):
        for rec in self:
            if rec.pharmacy_qty and not rec.pharmacy_product_id:
                raise ValidationError(
                    'Select a pharmacy/food product when entering a quantity.'
                )
            if rec.pharmacy_product_id and rec.pharmacy_qty:
                if rec.pharmacy_product_id.pashu_category not in (
                    'medicine', 'food'
                ):
                    raise ValidationError(
                        'Only medicine or food products can be added as '
                        'stock-controlled pharmacy items.'
                    )

    def write(self, vals):
        protected_fields = {
            'owner_id',
            'service_category',
            'medical_amount',
            'pharmacy_product_id',
            'pharmacy_qty',
            'grooming_boarding_amount',
        }
        if protected_fields.intersection(vals):
            if any(rec.state != 'draft' for rec in self):
                raise UserError(
                    'Invoice lines cannot be changed after confirmation. '
                    'Create a credit note or a new invoice for corrections.'
                )
        return super().write(vals)

    def action_confirm_and_deduct_stock(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError('Only draft invoices can be confirmed.')
            if rec.total_amount <= 0:
                raise UserError('An invoice must have a positive total.')
            if rec.pharmacy_product_id and rec.pharmacy_qty:
                product = rec.pharmacy_product_id
                if product.pashu_stock_qty < rec.pharmacy_qty:
                    raise ValidationError(
                        'Not enough stock for %s. Available: %s.'
                        % (product.display_name, product.pashu_stock_qty)
                    )
                product.pashu_stock_qty -= rec.pharmacy_qty
                rec.stock_deducted = True
            rec.state = 'paid' if rec.balance_due == 0 else 'confirmed'

    def action_mark_paid(self):
        for rec in self:
            if rec.state != 'confirmed':
                raise UserError(
                    'Only confirmed invoices can be marked as paid.'
                )
            rec.amount_paid = rec.total_amount
            rec.state = 'paid'
