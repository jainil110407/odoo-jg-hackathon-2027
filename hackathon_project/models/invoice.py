from odoo import models, fields, api
from odoo.exceptions import ValidationError


class PashuInvoice(models.Model):
    _name = 'pashumitra.invoice'
    _description = 'Clinic Bill & GST Invoice'
    _order = 'invoice_date desc'

    name = fields.Char(string='Bill #', default='INV/NEW', required=True)
    owner_id = fields.Many2one('res.partner', string='Pet Parent', required=True)
    invoice_date = fields.Date(string='Bill Date', default=fields.Date.today, required=True)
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
    pharmacy_product_id = fields.Many2one('product.template', string='Pharmacy / Food Item')
    pharmacy_qty = fields.Integer(string='Qty', default=0)
    pharmacy_amount = fields.Float(string='Pharmacy Subtotal (₹)', compute='_compute_totals', store=True)
    grooming_boarding_amount = fields.Float(string='Grooming / Boarding (₹)', default=0.0)
    discount_amount = fields.Float(
        string='Wellness Discount (10% Pharmacy)',
        compute='_compute_totals',
        store=True,
    )
    gst_amount = fields.Float(string='GST (18%)', compute='_compute_totals', store=True)
    total_amount = fields.Float(string='Grand Total (₹)', compute='_compute_totals', store=True)
    amount_paid = fields.Float(string='Amount Paid (₹)', default=0.0)
    balance_due = fields.Float(string='Balance Due (₹)', compute='_compute_totals', store=True)
    payment_mode = fields.Selection(
        [
            ('cash', 'Cash'),
            ('card', 'Card'),
            ('upi', 'UPI'),
        ],
        string='Payment Mode',
        default='upi',
    )
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('confirmed', 'Confirmed'),
            ('paid', 'Paid'),
        ],
        string='Status',
        default='draft',
        required=True,
    )
    stock_deducted = fields.Boolean(string='Stock Deducted', default=False, readonly=True)

    @api.onchange('service_category')
    def _onchange_service_category(self):
        if self.service_category == 'puppy_pack':
            self.medical_amount = 4500.0
        elif self.service_category == 'grooming':
            self.grooming_boarding_amount = 1500.0
        elif self.service_category == 'wellness':
            self.medical_amount = 8000.0

    @api.depends(
        'medical_amount',
        'pharmacy_product_id',
        'pharmacy_qty',
        'grooming_boarding_amount',
        'owner_id',
        'amount_paid',
    )
    def _compute_totals(self):
        for rec in self:
            unit_price = rec.pharmacy_product_id.list_price if rec.pharmacy_product_id else 0.0
            pharm = unit_price * rec.pharmacy_qty
            rec.pharmacy_amount = pharm
            has_plan = getattr(rec.owner_id, 'has_wellness_plan', False)
            disc = pharm * 0.10 if has_plan else 0.0
            rec.discount_amount = disc
            taxable = rec.medical_amount + (pharm - disc) + rec.grooming_boarding_amount
            rec.gst_amount = taxable * 0.18
            rec.total_amount = taxable + rec.gst_amount
            rec.balance_due = max(rec.total_amount - rec.amount_paid, 0.0)

    @api.constrains('medical_amount', 'grooming_boarding_amount', 'pharmacy_qty', 'amount_paid')
    def _check_positive_values(self):
        for rec in self:
            if (
                rec.medical_amount < 0
                or rec.grooming_boarding_amount < 0
                or rec.pharmacy_qty < 0
                or rec.amount_paid < 0
            ):
                raise ValidationError("Amounts and quantities cannot be negative.")

    def action_confirm_and_deduct_stock(self):
        for rec in self:
            if rec.pharmacy_product_id and rec.pharmacy_qty > 0 and not rec.stock_deducted:
                if hasattr(rec.pharmacy_product_id, 'pashu_stock_qty'):
                    if rec.pharmacy_product_id.pashu_stock_qty < rec.pharmacy_qty:
                        raise ValidationError("Not enough pharmacy stock to complete this bill!")
                    rec.pharmacy_product_id.pashu_stock_qty -= rec.pharmacy_qty
                rec.stock_deducted = True
            rec.state = 'paid' if rec.balance_due == 0 and rec.total_amount > 0 else 'confirmed'

    def action_mark_paid(self):
        for rec in self:
            rec.amount_paid = rec.total_amount
            rec.state = 'paid'