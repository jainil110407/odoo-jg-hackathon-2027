from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import timedelta


class PashuAppointment(models.Model):
    _name = 'pashumitra.appointment'
    _description = 'Vet & Grooming Appointment'
    _order = 'start_datetime desc'

    name = fields.Char(string='Reference', default='New', readonly=True)
    pet_id = fields.Many2one('pashumitra.pet', string='Pet', required=True)
    owner_id = fields.Many2one(
        'res.partner',
        related='pet_id.owner_id',
        store=True,
        string='Pet Parent',
    )
    service_type = fields.Selection(
        [
            ('vet', 'Vet Consultation (20 min)'),
            ('puppy_pack', 'Puppy Starter Pack (₹4,500)'),
            ('grooming', 'Full Grooming Session (60 min - ₹1,500)'),
        ],
        string='Service',
        required=True,
        default='vet',
    )
    is_emergency = fields.Boolean(string='Emergency Walk-in', default=False)
    staff_id = fields.Many2one(
        'hr.employee',
        string='Assigned Vet / Groomer',
        required=True,
    )
    room_id = fields.Many2one(
        'pashumitra.room',
        string='Consultation Room / Grooming Bay',
        required=True,
    )
    start_datetime = fields.Datetime(string='Start Time', required=True)
    end_datetime = fields.Datetime(
        string='End Time',
        compute='_compute_end_datetime',
        store=True,
    )
    state = fields.Selection(
        [
            ('scheduled', 'Scheduled'),
            ('in_progress', 'In Progress'),
            ('done', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='scheduled',
        required=True,
    )
    notes = fields.Text(string='Notes')

    @api.depends('start_datetime', 'service_type')
    def _compute_end_datetime(self):
        for rec in self:
            if rec.start_datetime:
                mins = 60 if rec.service_type == 'grooming' else 20
                rec.end_datetime = rec.start_datetime + timedelta(minutes=mins)
            else:
                rec.end_datetime = False

    @api.constrains('pet_id', 'staff_id', 'service_type')
    def _check_anxious_pet_groomer(self):
        for rec in self:
            if (
                rec.service_type == 'grooming'
                and rec.pet_id.temperament == 'anxious'
                and not getattr(rec.staff_id, 'is_senior', False)
            ):
                raise ValidationError(
                    "Anxious or reactive dogs must be assigned to a Senior Groomer."
                )

    @api.constrains('service_type', 'staff_id', 'room_id')
    def _check_staff_and_room_type(self):
        for rec in self:
            if not rec.staff_id or not rec.room_id:
                continue
            expected_role = 'groomer' if rec.service_type == 'grooming' else 'vet'
            if rec.staff_id.pashu_role and rec.staff_id.pashu_role != expected_role:
                raise ValidationError(
                    "Select a %s for this appointment." % expected_role
                )
            expected_room = 'grooming' if rec.service_type == 'grooming' else 'consultation'
            if rec.room_id.room_type != expected_room:
                raise ValidationError(
                    "Select a %s room for this appointment."
                    % expected_room
                )
            if (
                (rec.staff_id.attendance_status
                 and rec.staff_id.attendance_status != 'present')
                or not rec.staff_id.is_available_today
            ):
                raise ValidationError(
                    "The selected staff member is not marked available."
                )

    @api.constrains('start_datetime', 'end_datetime', 'staff_id', 'room_id', 'state')
    def _check_no_double_booking(self):
        for rec in self:
            if rec.state == 'cancelled' or not rec.start_datetime or not rec.end_datetime:
                continue
            overlapping = self.search([
                ('id', '!=', rec.id),
                ('state', '!=', 'cancelled'),
                ('start_datetime', '<', rec.end_datetime),
                ('end_datetime', '>', rec.start_datetime),
                '|',
                ('staff_id', '=', rec.staff_id.id),
                ('room_id', '=', rec.room_id.id),
            ])
            if overlapping:
                raise ValidationError(
                    "Double-booking conflict! The selected vet/groomer or room "
                    "is already booked during this time slot."
                )

    def action_start(self):
        self.write({'state': 'in_progress'})

    def action_mark_done(self):
        self.write({'state': 'done'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})