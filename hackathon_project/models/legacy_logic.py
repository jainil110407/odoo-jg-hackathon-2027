"""Business features retained from the original pm.* models.

These classes extend the canonical pashumitra.* models. They do not create
duplicate legacy pm.* models.
"""

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class PashuPetLegacyFeatures(models.Model):
    _inherit = 'pashumitra.pet'

    vaccine_ids = fields.One2many(
        'pashumitra.vaccine',
        'pet_id',
        string='Vaccinations',
    )
    visit_ids = fields.One2many(
        'pashumitra.appointment',
        'pet_id',
        string='Visits & Appointments',
    )


class PashuAppointmentLegacyFeatures(models.Model):
    _inherit = 'pashumitra.appointment'

    service_type = fields.Selection(
        selection_add=[
            ('wellness', 'Annual Wellness Plan (₹8,000/year)')
        ],
        ondelete={'wellness': 'set default'},
    )
    symptoms = fields.Text(string='Symptoms')
    visit_weight = fields.Float(string='Recorded Weight (kg)')
    diagnosis = fields.Text(string='Diagnosis')
    prescription = fields.Text(string='Prescription')
    pharmacy_product_id = fields.Many2one(
        'product.template',
        string='Prescribed Pharmacy Item',
    )
    pharmacy_qty = fields.Float(string='Pharmacy Quantity', default=1.0)
    payment_mode = fields.Selection(
        [('upi', 'UPI'), ('card', 'Card'), ('cash', 'Cash')],
        string='Payment Mode',
        default='upi',
    )
    service_fee = fields.Float(
        string='Service Fee', compute='_compute_visit_bill', store=True
    )
    pharmacy_fee = fields.Float(
        string='Pharmacy Fee', compute='_compute_visit_bill', store=True
    )
    gst_amount = fields.Float(
        string='GST 18%', compute='_compute_visit_bill', store=True
    )
    total_amount = fields.Float(
        string='Grand Total', compute='_compute_visit_bill', store=True
    )

    @api.depends(
        'service_type',
        'pharmacy_product_id',
        'pharmacy_product_id.list_price',
        'pharmacy_qty',
        'pet_id.owner_id.has_wellness_plan',
    )
    def _compute_visit_bill(self):
        prices = {
            'vet': 500.0,
            'puppy_pack': 4500.0,
            'grooming': 1500.0,
            'wellness': 8000.0,
        }
        for rec in self:
            service = prices.get(rec.service_type, 0.0)
            has_plan = bool(
                rec.pet_id
                and rec.pet_id.owner_id
                and rec.pet_id.owner_id.has_wellness_plan
            )
            if rec.service_type == 'vet' and has_plan:
                service = 0.0

            medicine = 0.0
            if rec.pharmacy_product_id:
                medicine = (
                    rec.pharmacy_product_id.list_price * rec.pharmacy_qty
                )
            if has_plan:
                medicine *= 0.90

            rec.service_fee = service
            rec.pharmacy_fee = medicine
            rec.gst_amount = round((service + medicine) * 0.18, 2)
            rec.total_amount = round(
                service + medicine + rec.gst_amount, 2
            )

    @api.constrains('pharmacy_qty', 'visit_weight')
    def _check_visit_quantities(self):
        for rec in self:
            if rec.pharmacy_qty < 0 or rec.visit_weight < 0:
                raise ValidationError(
                    'Pharmacy quantity and visit weight cannot be negative.'
                )
            if rec.pharmacy_qty % 1:
                raise ValidationError('Pharmacy quantity must be a whole number.')
            if rec.pharmacy_qty and not rec.pharmacy_product_id:
                raise ValidationError(
                    'Select a pharmacy item before entering a quantity.'
                )
            if rec.pharmacy_product_id and rec.pharmacy_qty:
                if rec.pharmacy_product_id.pashu_category not in (
                    'medicine', 'food'
                ):
                    raise ValidationError(
                        'Only medicine or food products can be prescribed '
                        'from clinic stock.'
                    )

    def action_mark_done(self):
        # Appointment completion records the visit and pet weight only.
        # Pharmacy stock is deducted by the invoice workflow, exactly once.
        for rec in self:
            if rec.state != 'done' and rec.visit_weight:
                rec.pet_id.weight_kg = rec.visit_weight
        return super().action_mark_done()


class PashuBoardingLegacyFeatures(models.Model):
    _inherit = 'pashumitra.boarding'

    morning_meds = fields.Text(string='Morning Medication')
    walked_today = fields.Boolean(string='Walked Today')
    photo_sent_today = fields.Boolean(string='Daily Photo Sent')
