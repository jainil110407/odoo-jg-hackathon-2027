from odoo import models, fields, api
from odoo.exceptions import ValidationError


class PashuBoarding(models.Model):
    _name = 'pashumitra.boarding'
    _description = 'Pet Boarding Reservation'
    _order = 'check_in desc'

    pet_id = fields.Many2one('pashumitra.pet', string='Pet', required=True, ondelete='cascade')
    owner_id = fields.Many2one('res.partner', related='pet_id.owner_id', store=True, string='Pet Parent')
    kennel_id = fields.Many2one('pashumitra.kennel', string='Kennel', required=True)
    check_in = fields.Date(string='Check-in Date', required=True, default=fields.Date.today)
    check_out = fields.Date(string='Check-out Date', required=True)
    nights = fields.Integer(string='Nights', compute='_compute_nights_and_fee', store=True)
    total_fee = fields.Float(string='Total Fee (₹900/night)', compute='_compute_nights_and_fee', store=True)
    advance_paid = fields.Float(string='50% Advance Paid (₹)', default=0.0)
    balance_due = fields.Float(string='Balance Due at Check-out (₹)', compute='_compute_nights_and_fee', store=True)
    special_diet = fields.Text(string='Special Diet Instructions')
    medication_notes = fields.Text(string='Morning/Evening Medication')
    feeding_done = fields.Boolean(string="Today's Meals Given", default=False)
    medication_done = fields.Boolean(string="Today's Medication Given", default=False)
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

    @api.depends('check_in', 'check_out', 'advance_paid')
    def _compute_nights_and_fee(self):
        for rec in self:
            if rec.check_in and rec.check_out and rec.check_out > rec.check_in:
                rec.nights = (rec.check_out - rec.check_in).days
                rec.total_fee = rec.nights * 900.0
                rec.balance_due = max(rec.total_fee - rec.advance_paid, 0.0)
            else:
                rec.nights = 0
                rec.total_fee = 0.0
                rec.balance_due = 0.0

    @api.constrains('advance_paid')
    def _check_positive_advance(self):
        for rec in self:
            if rec.advance_paid < 0:
                raise ValidationError("Advance paid cannot be negative.")

    @api.constrains('pet_id', 'kennel_id', 'check_in', 'check_out', 'state')
    def _check_kennel_availability(self):
        for rec in self:
            if rec.state == 'cancelled':
                continue
            if rec.check_out <= rec.check_in:
                raise ValidationError("Check-out date must be after check-in date.")
            if rec.pet_id.species != rec.kennel_id.species:
                raise ValidationError(
                    f"Cannot place a {rec.pet_id.species} in a {rec.kennel_id.species} kennel."
                )
            overlap = self.search([
                ('id', '!=', rec.id),
                ('state', '!=', 'cancelled'),
                ('kennel_id', '=', rec.kennel_id.id),
                ('check_in', '<', rec.check_out),
                ('check_out', '>', rec.check_in),
            ])
            if overlap:
                raise ValidationError(
                    f"Kennel {rec.kennel_id.name} is already booked for those dates."
                )

    def action_check_in(self):
        self.write({'state': 'checked_in'})

    def action_check_out(self):
        self.write({'state': 'checked_out'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})