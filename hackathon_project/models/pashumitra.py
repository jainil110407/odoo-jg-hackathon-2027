from datetime import timedelta
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class PetResource(models.Model):
    _name = "pm.resource"
    _description = "Clinic Staff, Room or Kennel"

    name = fields.Char(required=True)
    resource_type = fields.Selection(
        [
            ("vet", "Vet"),
            ("groomer", "Groomer"),
            ("room", "Consultation Room"),
            ("bay", "Grooming Bay"),
            ("kennel_dog", "Dog Kennel"),
            ("kennel_cat", "Cat Kennel"),
        ],
        required=True,
    )
    is_senior = fields.Boolean(string="Senior Groomer")
    active = fields.Boolean(default=True)


class PetProfile(models.Model):
    _name = "pm.pet"
    _description = "Pet Profile & Digital Health Card"

    name = fields.Char(string="Pet Name", required=True)
    owner_id = fields.Many2one("res.partner", string="Pet Parent", required=True)
    species = fields.Selection(
        [("dog", "Dog"), ("cat", "Cat")],
        required=True,
        default="dog",
    )
    breed = fields.Char()
    age_months = fields.Integer(string="Age (Months)")
    weight_kg = fields.Float(string="Current Weight (kg)")
    allergies = fields.Text()
    temperament = fields.Selection(
        [("calm", "Calm"), ("anxious", "Anxious / Reactive")],
        default="calm",
        required=True,
    )
    has_wellness_plan = fields.Boolean(
        string="Annual Wellness Plan (10% Pharmacy Off)"
    )
    photo = fields.Image(string="Pet Photo")
    certificate_file = fields.Binary(string="Vaccination Certificate")
    certificate_name = fields.Char()
    vaccine_ids = fields.One2many("pm.vaccine", "pet_id", string="Vaccinations")
    visit_ids = fields.One2many(
        "pm.appointment", "pet_id", string="Visits & Appointments"
    )


class PetVaccine(models.Model):
    _name = "pm.vaccine"
    _description = "Pet Vaccination Tracker"

    pet_id = fields.Many2one("pm.pet", required=True, ondelete="cascade")
    vaccine_name = fields.Char(required=True)
    given_date = fields.Date(default=fields.Date.today, required=True)
    due_date = fields.Date(required=True)
    is_due_soon = fields.Boolean(compute="_compute_due_status", store=True)

    @api.depends("due_date")
    def _compute_due_status(self):
        limit = fields.Date.today() + timedelta(days=7)
        for rec in self:
            rec.is_due_soon = bool(rec.due_date and rec.due_date <= limit)


class PetProduct(models.Model):
    _name = "pm.inventory"
    _description = "Pharmacy Medicine & Pet Food Stock"

    name = fields.Char(required=True)
    item_kind = fields.Selection(
        [("medicine", "Medicine / Vaccine"), ("food", "Pet Food")],
        required=True,
    )
    qty_on_hand = fields.Float(string="Stock Qty", default=0.0)
    reorder_level = fields.Float(string="Low Stock Alert At", default=5.0)
    unit_price = fields.Float(string="Unit Price (INR)", required=True)
    expiry_date = fields.Date()
    low_stock_alert = fields.Boolean(compute="_compute_alerts", store=True)
    expiring_soon = fields.Boolean(compute="_compute_alerts", store=True)

    @api.depends("qty_on_hand", "reorder_level", "expiry_date")
    def _compute_alerts(self):
        next_week = fields.Date.today() + timedelta(days=7)
        for rec in self:
            rec.low_stock_alert = rec.qty_on_hand <= rec.reorder_level
            rec.expiring_soon = bool(
                rec.expiry_date and rec.expiry_date <= next_week
            )


class PetAppointment(models.Model):
    _name = "pm.appointment"
    _description = "Enquiry, Appointment & Clinical Visit"

    name = fields.Char(string="Reference", required=True, default="New")
    pet_id = fields.Many2one("pm.pet", required=True)
    owner_id = fields.Many2one(
        related="pet_id.owner_id", store=True, readonly=True
    )
    temperament = fields.Selection(
        related="pet_id.temperament", readonly=True
    )
    service_type = fields.Selection(
        [
            ("consult", "General Vet Consultation (20 min)"),
            ("puppy_pack", "Puppy Starter Pack (INR 4,500)"),
            ("grooming", "Full Grooming Session (60 min, INR 1,500)"),
            ("wellness", "Annual Wellness Plan (INR 8,000 / yr)"),
        ],
        required=True,
        default="consult",
    )
    state = fields.Selection(
        [
            ("enquiry", "Enquiry"),
            ("booked", "Booked"),
            ("done", "Completed"),
            ("cancelled", "Cancelled"),
        ],
        default="enquiry",
        required=True,
    )
    start_dt = fields.Datetime(string="Start Time", required=True)
    end_dt = fields.Datetime(
        string="End Time", compute="_compute_end_dt", store=True
    )
    staff_id = fields.Many2one(
        "pm.resource",
        string="Vet / Groomer",
        domain="[('resource_type', 'in', ('vet', 'groomer'))]",
    )
    room_id = fields.Many2one(
        "pm.resource",
        string="Room / Bay",
        domain="[('resource_type', 'in', ('room', 'bay'))]",
    )
    is_emergency = fields.Boolean(string="Emergency Walk-In")
    reminder_due_tomorrow = fields.Boolean(
        compute="_compute_flags", store=True
    )
    is_converted = fields.Boolean(
        string="Converted to Visit", compute="_compute_flags", store=True
    )
    symptoms = fields.Text()
    visit_weight = fields.Float(string="Recorded Weight (kg)")
    diagnosis = fields.Text()
    prescription = fields.Text()
    pharmacy_item_id = fields.Many2one(
        "pm.inventory", string="Prescribed Item"
    )
    pharmacy_qty = fields.Float(string="Qty", default=1.0)
    payment_mode = fields.Selection(
        [("upi", "UPI"), ("card", "Card"), ("cash", "Cash")],
        default="upi",
    )
    service_fee = fields.Float(
        string="Service Subtotal (INR)", compute="_compute_bill", store=True
    )
    pharmacy_fee = fields.Float(
        string="Pharmacy Subtotal (INR)", compute="_compute_bill", store=True
    )
    gst_amount = fields.Float(
        string="GST 18% (INR)", compute="_compute_bill", store=True
    )
    total_amount = fields.Float(
        string="Grand Total (INR)", compute="_compute_bill", store=True
    )

    @api.depends("start_dt", "service_type")
    def _compute_end_dt(self):
        for rec in self:
            if not rec.start_dt:
                rec.end_dt = False
                continue
            mins = 60 if rec.service_type == "grooming" else 20
            rec.end_dt = rec.start_dt + timedelta(minutes=mins)

    @api.depends("start_dt", "state")
    def _compute_flags(self):
        tomorrow = fields.Date.today() + timedelta(days=1)
        for rec in self:
            local_dt = (
                fields.Datetime.context_timestamp(rec, rec.start_dt)
                if rec.start_dt
                else False
            )
            rec.reminder_due_tomorrow = bool(
                local_dt
                and local_dt.date() == tomorrow
                and rec.state == "booked"
            )
            rec.is_converted = rec.state in ("booked", "done")

    @api.depends(
        "service_type",
        "pharmacy_item_id",
        "pharmacy_qty",
        "pet_id.has_wellness_plan",
    )
    def _compute_bill(self):
        base_map = {
            "consult": 500.0,
            "puppy_pack": 4500.0,
            "grooming": 1500.0,
            "wellness": 8000.0,
        }
        for rec in self:
            svc = base_map.get(rec.service_type, 0.0)
            if rec.service_type == "consult" and rec.pet_id.has_wellness_plan:
                svc = 0.0
            med = (
                (rec.pharmacy_item_id.unit_price * rec.pharmacy_qty)
                if rec.pharmacy_item_id
                else 0.0
            )
            if rec.pet_id.has_wellness_plan:
                med *= 0.90
            rec.service_fee = svc
            rec.pharmacy_fee = med
            rec.gst_amount = round((svc + med) * 0.18, 2)
            rec.total_amount = round(svc + med + rec.gst_amount, 2)

    @api.constrains(
        "start_dt",
        "end_dt",
        "staff_id",
        "room_id",
        "service_type",
        "pet_id",
        "state",
        "is_emergency",
    )
    def _check_schedule_rules(self):
        for rec in self:
            if rec.state == "cancelled" or not rec.start_dt or not rec.end_dt:
                continue
            if (
                rec.service_type == "grooming"
                and rec.pet_id.temperament == "anxious"
            ):
                if not rec.staff_id or not rec.staff_id.is_senior:
                    raise ValidationError(
                        "Anxious or reactive dogs must be assigned to the senior groomer."
                    )
            if rec.staff_id and not rec.staff_id.active:
                raise ValidationError(
                    f"{rec.staff_id.name} is unavailable (marked inactive)."
                )
            local_start = fields.Datetime.context_timestamp(rec, rec.start_dt)
            local_end = fields.Datetime.context_timestamp(rec, rec.end_dt)
            if not rec.is_emergency and (
                local_start.hour < 9
                or local_end.hour > 20
                or (local_end.hour == 20 and local_end.minute > 0)
            ):
                raise ValidationError(
                    "Regular appointments must be scheduled between 9:00 AM and 8:00 PM."
                )
            domain = [
                ("id", "!=", rec.id),
                ("state", "in", ("enquiry", "booked")),
                ("start_dt", "<", rec.end_dt),
                ("end_dt", ">", rec.start_dt),
            ]
            if rec.staff_id and self.search_count(
                domain + [("staff_id", "=", rec.staff_id.id)]
            ):
                raise ValidationError(
                    f"{rec.staff_id.name} is already booked in that time slot."
                )
            if rec.room_id and self.search_count(
                domain + [("room_id", "=", rec.room_id.id)]
            ):
                raise ValidationError(
                    f"{rec.room_id.name} is already occupied in that time slot."
                )

    def action_book(self):
        self.write({"state": "booked"})

    def action_complete(self):
        for rec in self:
            if rec.pharmacy_item_id and rec.pharmacy_qty > 0:
                if rec.pharmacy_item_id.qty_on_hand < rec.pharmacy_qty:
                    raise ValidationError(
                        f"Insufficient stock for {rec.pharmacy_item_id.name}."
                    )
                rec.pharmacy_item_id.qty_on_hand -= rec.pharmacy_qty
            if rec.visit_weight:
                rec.pet_id.weight_kg = rec.visit_weight
            rec.state = "done"


class PetBoarding(models.Model):
    _name = "pm.boarding"
    _description = "Overnight Kennel Boarding"

    pet_id = fields.Many2one("pm.pet", required=True)
    species = fields.Selection(
        related="pet_id.species", store=True, readonly=True
    )
    kennel_id = fields.Many2one(
        "pm.resource",
        required=True,
        domain="[('resource_type', 'in', ('kennel_dog', 'kennel_cat'))]",
    )
    check_in = fields.Date(required=True, default=fields.Date.today)
    check_out = fields.Date(required=True)
    special_diet = fields.Text()
    morning_meds = fields.Text()
    fed_today = fields.Boolean(string="2 Meals Given")
    walked_today = fields.Boolean(string="Walked Today")
    meds_given_today = fields.Boolean(string="Morning Meds Given")
    photo_sent_today = fields.Boolean(string="Daily Photo Sent")
    nights = fields.Integer(compute="_compute_billing", store=True)
    total_with_gst = fields.Float(
        string="Total w/ GST (INR)", compute="_compute_billing", store=True
    )
    advance_due = fields.Float(
        string="50% Advance (INR)", compute="_compute_billing", store=True
    )
    balance_due = fields.Float(
        string="Balance at Check-Out (INR)",
        compute="_compute_billing",
        store=True,
    )
    advance_paid = fields.Boolean()
    state = fields.Selection(
        [
            ("reserved", "Reserved"),
            ("checked_in", "Checked In"),
            ("checked_out", "Checked Out"),
        ],
        default="reserved",
    )

    @api.depends("check_in", "check_out", "advance_paid")
    def _compute_billing(self):
        for rec in self:
            n = (
                max((rec.check_out - rec.check_in).days, 1)
                if (rec.check_in and rec.check_out)
                else 1
            )
            total = round(n * 900.0 * 1.18, 2)
            adv = round(total * 0.5, 2)
            rec.nights = n
            rec.total_with_gst = total
            rec.advance_due = adv
            rec.balance_due = round(
                total - (adv if rec.advance_paid else 0.0), 2
            )

    @api.constrains("kennel_id", "pet_id", "check_in", "check_out", "state")
    def _check_kennel(self):
        for rec in self:
            if rec.check_out <= rec.check_in:
                raise ValidationError(
                    "Check-out date must be after check-in date."
                )
            expected = (
                "kennel_dog" if rec.pet_id.species == "dog" else "kennel_cat"
            )
            if rec.kennel_id.resource_type != expected:
                raise ValidationError(
                    "Assign dogs to dog kennels (8) and cats to cat kennels (4)."
                )
            if rec.state != "checked_out":
                clash = self.search_count(
                    [
                        ("id", "!=", rec.id),
                        ("state", "!=", "checked_out"),
                        ("kennel_id", "=", rec.kennel_id.id),
                        ("check_in", "<", rec.check_out),
                        ("check_out", ">", rec.check_in),
                    ]
                )
                if clash:
                    raise ValidationError(
                        f"{rec.kennel_id.name} is already booked for those dates."
                    )

    def action_mark_advance_paid(self):
        self.write({"advance_paid": True})

    def action_check_in(self):
        self.write({"state": "checked_in"})

    def action_check_out(self):
        self.write({"state": "checked_out"})
