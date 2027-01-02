from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date, timedelta


class PashuMedicalRecord(models.Model):
    _name = 'pashumitra.medical.record'
    _description = 'Medical Visit & Prescription'
    _order = 'visit_date desc'

    pet_id = fields.Many2one('pashumitra.pet', string='Pet', required=True, ondelete='cascade')
    owner_id = fields.Many2one('res.partner', related='pet_id.owner_id', store=True, string='Pet Parent')
    vet_id = fields.Many2one('hr.employee', string='Attending Vet')
    visit_date = fields.Date(string='Visit Date', default=fields.Date.today, required=True)
    weight_kg = fields.Float(string='Weight at Visit (kg)', default=0.0)
    symptoms = fields.Text(string='Symptoms')
    diagnosis = fields.Text(string='Diagnosis', required=True)
    prescription = fields.Text(string='Prescribed Medicines & Notes')
    next_checkup_date = fields.Date(string='Next Check-up Date')
    reminder_sent = fields.Boolean(string='Check-up Reminder Sent', default=False)

    @api.constrains('weight_kg')
    def _check_weight(self):
        for rec in self:
            if rec.weight_kg < 0:
                raise ValidationError("Weight cannot be negative.")

    @api.constrains('next_checkup_date', 'visit_date')
    def _check_next_checkup_date(self):
        for rec in self:
            if rec.next_checkup_date and rec.visit_date and rec.next_checkup_date < rec.visit_date:
                raise ValidationError("Next check-up date cannot be before the visit date.")

    @api.model
    def cron_send_all_reminders(self):
        """Runs daily via Scheduled Action to alert pet parents & front desk."""
        today = date.today()
        tomorrow = today + timedelta(days=1)
        checkup_window = today + timedelta(days=3)
        vaccine_window = today + timedelta(days=7)

        # 1. Upcoming Follow-up Check-up Reminders (within 3 days)
        checkups = self.search([
            ('next_checkup_date', '>=', today),
            ('next_checkup_date', '<=', checkup_window),
            ('reminder_sent', '=', False),
        ])
        for rec in checkups:
            rec.pet_id.owner_id.message_post(
                body=f"🩺 Reminder: {rec.pet_id.name}'s follow-up check-up is due on {rec.next_checkup_date}.",
                subject=f"Check-up Reminder for {rec.pet_id.name}",
            )
            rec.reminder_sent = True

        # 2. Vaccination Due Alerts (within 7 days)
        vaccines = self.env['pashumitra.vaccine'].search([
            ('next_due_date', '>=', today),
            ('next_due_date', '<=', vaccine_window),
        ])
        for v in vaccines:
            v.pet_id.owner_id.message_post(
                body=f"💉 Vaccine Alert: {v.pet_id.name} is due for {v.vaccine_name} on {v.next_due_date}.",
                subject=f"Vaccination Due: {v.pet_id.name}",
            )

        # 3. Tomorrow's Appointment Reminders
        appointments = self.env['pashumitra.appointment'].search([
            ('state', '=', 'scheduled'),
        ])
        for appt in appointments:
            if appt.start_datetime and appt.start_datetime.date() == tomorrow:
                appt.owner_id.message_post(
                    body=(
                        f"📅 Appointment Reminder: {appt.pet_id.name} has a "
                        f"{appt.service_type} visit tomorrow at {appt.start_datetime.strftime('%H:%M')}."
                    ),
                    subject=f"Tomorrow's Appointment for {appt.pet_id.name}",
                )


class PashuVaccine(models.Model):
    _name = 'pashumitra.vaccine'
    _description = 'Vaccination Tracker'
    _order = 'next_due_date asc'

    pet_id = fields.Many2one('pashumitra.pet', string='Pet', required=True, ondelete='cascade')
    owner_id = fields.Many2one('res.partner', related='pet_id.owner_id', store=True, string='Pet Parent')
    vaccine_name = fields.Selection(
        [
            ('rabies', 'Rabies'),
            ('7in1', '7-in-1 Booster'),
            ('deworming', 'Deworming'),
        ],
        string='Vaccine / Treatment',
        required=True,
    )
    date_given = fields.Date(string='Date Given', default=fields.Date.today, required=True)
    next_due_date = fields.Date(string='Next Due Date', required=True)
    is_due_soon = fields.Boolean(
        string='Due Within 7 Days',
        compute='_compute_due_status',
        store=False,
    )

    @api.depends('next_due_date')
    def _compute_due_status(self):
        today = date.today()
        for rec in self:
            rec.is_due_soon = bool(
                rec.next_due_date and today <= rec.next_due_date <= today + timedelta(days=7)
            )

    @api.constrains('date_given', 'next_due_date')
    def _check_dates(self):
        for rec in self:
            if rec.date_given and rec.next_due_date and rec.next_due_date < rec.date_given:
                raise ValidationError("Next due date cannot be before the date given.")