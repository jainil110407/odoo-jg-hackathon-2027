from odoo import models, fields, api
from odoo.exceptions import ValidationError


class PashuBoarding(models.Model):
    _name = 'pashumitra.boarding'
    _description = 'Pet Boarding Reservation'
    _order = 'check_in desc'

    pet_id = fields.Many2one(
        'pashumitra.pet',
        string='Pet',
        required=True,
        ondelete='cascade',
    )

    owner_id = fields.Many2one(
        'res.partner',
        related='pet_id.owner_id',
        store=True,
        string='Pet Parent',
    )

    kennel_id = fields.Many2one(
        'pashumitra.kennel',
        string='Kennel',
        required=True,
    )

    check_in = fields.Date(
        string='Check-in Date',
        required=True,
        default=fields.Date.today,
    )

    check_out = fields.Date(
        string='Check-out Date',
        required=True,
    )

    nights = fields.Integer(
        string='Nights',
        compute='_compute_nights_and_fee',
        store=True,
    )

    total_fee = fields.Float(
        string='Base Boarding Fee',
        compute='_compute_nights_and_fee',
        store=True,
    )

    gst_amount = fields.Float(
        string='GST (18%)',
        compute='_compute_nights_and_fee',
        store=True,
    )

    total_with_gst = fields.Float(
        string='Total Including GST',
        compute='_compute_nights_and_fee',
        store=True,
    )

    advance_due = fields.Float(
        string='50% Advance Due',
        compute='_compute_nights_and_fee',
        store=True,
    )

    advance_paid = fields.Float(
        string='Advance Paid (₹)',
        default=0.0,
    )

    balance_due = fields.Float(
        string='Balance Due',
        compute='_compute_nights_and_fee',
        store=True,
    )

    advance_paid_flag = fields.Boolean(
        string='50% Advance Received',
        compute='_compute_nights_and_fee',
        store=True,
    )

    special_diet = fields.Text(
        string='Special Diet Instructions',
    )

    medication_notes = fields.Text(
        string='Morning/Evening Medication',
    )

    feeding_done = fields.Boolean(
        string="Today's Meals Given",
        default=False,
    )

    medication_done = fields.Boolean(
        string="Today's Medication Given",
        default=False,
    )

    state = fields.Selection(
        [
            ('booked', 'Booked'),
            ('checked_in', 'Checked In'),
            ('checked_out', 'Checked Out'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='booked',
        required=True,
    )

    @api.depends(
        'check_in',
        'check_out',
        'advance_paid',
    )
    def _compute_nights_and_fee(self):
        for rec in self:

            if (
                rec.check_in
                and rec.check_out
                and rec.check_out > rec.check_in
            ):
                nights = (rec.check_out - rec.check_in).days
                base_fee = nights * 900.0
                gst = round(base_fee * 0.18, 2)
                total = round(base_fee + gst, 2)

                rec.nights = nights
                rec.total_fee = base_fee
                rec.gst_amount = gst
                rec.total_with_gst = total
                rec.advance_due = round(total * 0.50, 2)

                rec.balance_due = round(
                    max(total - rec.advance_paid, 0.0),
                    2,
                )

                rec.advance_paid_flag = (
                    rec.advance_paid >= rec.advance_due
                    and rec.advance_due > 0
                )

            else:
                rec.nights = 0
                rec.total_fee = 0.0
                rec.gst_amount = 0.0
                rec.total_with_gst = 0.0
                rec.advance_due = 0.0
                rec.balance_due = 0.0
                rec.advance_paid_flag = False

    @api.constrains('advance_paid')
    def _check_positive_advance(self):
        for rec in self:
            if rec.advance_paid < 0:
                raise ValidationError(
                    "Advance paid cannot be negative."
                )

    @api.constrains(
        'pet_id',
        'kennel_id',
        'check_in',
        'check_out',
        'state',
    )
    def _check_kennel_availability(self):
        for rec in self:

            if rec.state == 'cancelled':
                continue

            if (
                rec.check_in
                and rec.check_out
                and rec.check_out <= rec.check_in
            ):
                raise ValidationError(
                    "Check-out date must be after check-in date."
                )

            if (
                rec.pet_id
                and rec.kennel_id
                and rec.pet_id.species != rec.kennel_id.species
            ):
                raise ValidationError(
                    f"Cannot place a {rec.pet_id.species} "
                    f"in a {rec.kennel_id.species} kennel."
                )

            if not rec.kennel_id or not rec.check_in or not rec.check_out:
                continue

            overlap = self.search([
                ('id', '!=', rec.id),
                ('state', '!=', 'cancelled'),
                ('kennel_id', '=', rec.kennel_id.id),
                ('check_in', '<', rec.check_out),
                ('check_out', '>', rec.check_in),
            ])

            if overlap:
                raise ValidationError(
                    f"Kennel {rec.kennel_id.name} "
                    "is already booked for those dates."
                )

    def action_check_in(self):
        self.write({
            'state': 'checked_in',
        })

    def action_check_out(self):
        self.write({
            'state': 'checked_out',
        })

    def action_cancel(self):
        self.write({
            'state': 'cancelled',
        })
