import logging
from datetime import timedelta

from odoo import models, fields, api
from odoo.exceptions import ValidationError


_logger = logging.getLogger(__name__)


class PashuMedicalRecord(models.Model):
    _name = 'pashumitra.medical.record'
    _description = 'Medical Visit & Prescription'
    _order = 'visit_date desc'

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

    vet_id = fields.Many2one(
        'hr.employee',
        string='Attending Vet',
    )

    visit_date = fields.Date(
        string='Visit Date',
        default=fields.Date.today,
        required=True,
    )

    weight_kg = fields.Float(
        string='Weight at Visit (kg)',
        default=0.0,
    )

    symptoms = fields.Text(string='Symptoms')
    diagnosis = fields.Text(string='Diagnosis', required=True)
    prescription = fields.Text(string='Prescribed Medicines & Notes')

    next_checkup_date = fields.Date(
        string='Next Check-up Date',
    )

    reminder_sent = fields.Boolean(
        string='Check-up Reminder Sent',
        default=False,
        copy=False,
    )

    @api.constrains('weight_kg')
    def _check_weight(self):
        for rec in self:
            if rec.weight_kg < 0:
                raise ValidationError(
                    "Weight cannot be negative."
                )

    @api.constrains('next_checkup_date', 'visit_date')
    def _check_next_checkup_date(self):
        for rec in self:
            if (
                rec.next_checkup_date
                and rec.visit_date
                and rec.next_checkup_date < rec.visit_date
            ):
                raise ValidationError(
                    "Next check-up date cannot be before the visit date."
                )

    def write(self, vals):
        # If the next check-up date changes, allow a new reminder.
        if 'next_checkup_date' in vals:
            vals = dict(vals)
            vals['reminder_sent'] = False

        return super().write(vals)

    @api.model
    def cron_send_all_reminders(self):
        """
        Daily scheduled action.

        Sends:
        1. Follow-up check-up reminders within 3 days.
        2. Vaccine reminders within 7 days.
        3. Appointment reminders for tomorrow.

        Returns counts so the method can be tested manually.
        """

        today = fields.Date.context_today(self)
        tomorrow = today + timedelta(days=1)

        checkup_window = today + timedelta(days=3)
        vaccine_window = today + timedelta(days=7)

        counts = {
            'checkups': 0,
            'vaccines': 0,
            'appointments': 0,
        }

        # -------------------------------------------------
        # 1. FOLLOW-UP CHECK-UP REMINDERS
        # -------------------------------------------------

        checkups = self.search([
            ('next_checkup_date', '>=', today),
            ('next_checkup_date', '<=', checkup_window),
            ('reminder_sent', '=', False),
        ])

        for rec in checkups:
            if not rec.owner_id:
                _logger.warning(
                    "No pet owner found for medical record ID %s.",
                    rec.id,
                )
                continue

            rec.owner_id.message_post(
                body=(
                    f"🩺 Reminder: {rec.pet_id.name}'s "
                    f"follow-up check-up is due on "
                    f"{rec.next_checkup_date}."
                ),
                subject=(
                    f"Check-up Reminder for {rec.pet_id.name}"
                ),
            )

            rec.reminder_sent = True
            counts['checkups'] += 1

        # -------------------------------------------------
        # 2. VACCINATION REMINDERS
        # -------------------------------------------------

        vaccines = self.env['pashumitra.vaccine'].search([
            ('next_due_date', '>=', today),
            ('next_due_date', '<=', vaccine_window),
            ('reminder_sent', '=', False),
        ])

        for vaccine in vaccines:
            if not vaccine.owner_id:
                _logger.warning(
                    "No pet owner found for vaccine record ID %s.",
                    vaccine.id,
                )
                continue

            vaccine.owner_id.message_post(
                body=(
                    f"💉 Vaccine Alert: {vaccine.pet_id.name} "
                    f"is due for {vaccine.vaccine_name} "
                    f"on {vaccine.next_due_date}."
                ),
                subject=(
                    f"Vaccination Due: {vaccine.pet_id.name}"
                ),
            )

            vaccine.reminder_sent = True
            counts['vaccines'] += 1

        # -------------------------------------------------
        # 3. TOMORROW'S APPOINTMENT REMINDERS
        # -------------------------------------------------

        appointments = self.env['pashumitra.appointment'].search([
            ('state', '=', 'scheduled'),
            ('reminder_sent', '=', False),
        ])

        for appointment in appointments:
            if not appointment.start_datetime:
                continue

            appointment_date = appointment.start_datetime.date()

            if appointment_date != tomorrow:
                continue

            if not appointment.owner_id:
                _logger.warning(
                    "No owner found for appointment ID %s.",
                    appointment.id,
                )
                continue

            appointment.owner_id.message_post(
                body=(
                    f"📅 Appointment Reminder: "
                    f"{appointment.pet_id.name} has a "
                    f"{appointment.service_type} visit tomorrow "
                    f"at {appointment.start_datetime.strftime('%H:%M')}."
                ),
                subject=(
                    f"Tomorrow's Appointment for "
                    f"{appointment.pet_id.name}"
                ),
            )

            appointment.reminder_sent = True
            counts['appointments'] += 1

        # -------------------------------------------------
        # 4. LOGGING AND TESTING RESULT
        # -------------------------------------------------

        _logger.info(
            "PashuMitra reminder run completed: "
            "%s check-ups, %s vaccines, %s appointments.",
            counts['checkups'],
            counts['vaccines'],
            counts['appointments'],
        )

        return counts


class PashuVaccine(models.Model):
    _name = 'pashumitra.vaccine'
    _description = 'Vaccination Tracker'
    _order = 'next_due_date asc'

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

    vaccine_name = fields.Selection(
        [
            ('rabies', 'Rabies'),
            ('7in1', '7-in-1 Booster'),
            ('deworming', 'Deworming'),
        ],
        string='Vaccine / Treatment',
        required=True,
    )

    date_given = fields.Date(
        string='Date Given',
        default=fields.Date.today,
        required=True,
    )

    next_due_date = fields.Date(
        string='Next Due Date',
        required=True,
    )

    reminder_sent = fields.Boolean(
        string='Vaccine Reminder Sent',
        default=False,
        copy=False,
    )

    is_due_soon = fields.Boolean(
        string='Due Within 7 Days',
        compute='_compute_due_status',
        store=False,
    )

    @api.depends('next_due_date')
    def _compute_due_status(self):
        today = fields.Date.context_today(self)

        for rec in self:
            rec.is_due_soon = bool(
                rec.next_due_date
                and today <= rec.next_due_date
                <= today + timedelta(days=7)
            )

    def write(self, vals):
        # A changed due date should allow a fresh reminder.
        if 'next_due_date' in vals:
            vals = dict(vals)
            vals['reminder_sent'] = False

        return super().write(vals)

    @api.constrains('date_given', 'next_due_date')
    def _check_dates(self):
        for rec in self:
            if (
                rec.date_given
                and rec.next_due_date
                and rec.next_due_date < rec.date_given
            ):
                raise ValidationError(
                    "Next due date cannot be before the date given."
                )


class PashuAppointmentReminder(models.Model):
    _inherit = 'pashumitra.appointment'

    reminder_sent = fields.Boolean(
        string='Appointment Reminder Sent',
        default=False,
        copy=False,
    )

    def write(self, vals):
        # If the appointment time changes, allow a fresh reminder.
        if 'start_datetime' in vals:
            vals = dict(vals)
            vals['reminder_sent'] = False

        return super().write(vals)
