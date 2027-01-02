from odoo import models, fields, api
from datetime import date, timedelta


# 1. Extend Built-in Contacts (Pet Parents & Enquiries)
class ResPartner(models.Model):
    _inherit = 'res.partner'

    pashu_stage = fields.Selection(
        [
            ('enquiry', 'Enquiry'),
            ('active', 'Active Client'),
        ],
        string='Clinic Status',
        default='enquiry',
    )
    enquiry_source = fields.Selection(
        [
            ('phone', 'Phone Call'),
            ('walkin', 'Walk-in'),
            ('whatsapp', 'WhatsApp'),
        ],
        string='Enquiry Source',
        default='walkin',
    )
    has_wellness_plan = fields.Boolean(
        string='Annual Wellness Plan (₹8,000/yr)',
        default=False,
    )
    wellness_expiry = fields.Date(string='Wellness Plan Expiry')
    pet_ids = fields.One2many(
        'pashumitra.pet',
        'owner_id',
        string='Pets',
    )
    pet_count = fields.Integer(
        string='Pets Count',
        compute='_compute_pet_count',
    )

    @api.depends('pet_ids')
    def _compute_pet_count(self):
        for rec in self:
            rec.pet_count = len(rec.pet_ids)

    def action_convert_to_client(self):
        self.write({'pashu_stage': 'active'})


# 2. Extend Built-in Employees (Vets, Groomers, Senior Flag, Attendance & Salary)
class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    pashu_role = fields.Selection(
        [
            ('vet', 'Veterinarian'),
            ('groomer', 'Groomer'),
            ('staff', 'Front Desk / Manager'),
        ],
        string='Clinic Role',
    )
    is_senior = fields.Boolean(
        string='Senior Groomer (Handles Anxious Pets)',
        default=False,
    )
    is_available_today = fields.Boolean(
        string='Available Today',
        default=True,
    )
    attendance_status = fields.Selection(
        [
            ('present', 'Present'),
            ('leave', 'On Leave'),
            ('sick', 'Sick'),
        ],
        string="Today's Attendance",
        default='present',
    )
    monthly_salary = fields.Float(string='Monthly Salary (₹)', default=0.0)


# 3. Extend Built-in Products (Pharmacy Stock, Low-Stock & Expiry Alerts)
class ProductTemplate(models.Model):
    _inherit = 'product.template'

    pashu_category = fields.Selection(
        [
            ('medicine', 'Medicine / Vaccine'),
            ('food', 'Pet Food'),
            ('service', 'Clinic Service Package'),
        ],
        string='PashuMitra Category',
    )
    pashu_stock_qty = fields.Integer(string='Clinic Stock Qty', default=0)
    min_threshold = fields.Integer(string='Low Stock Alert Level', default=5)
    expiry_date = fields.Date(string='Batch Expiry Date')
    is_low_stock = fields.Boolean(
        string='Low Stock Alert',
        compute='_compute_stock_alerts',
    )
    is_expiring_soon = fields.Boolean(
        string='Expiring Soon (≤14 Days)',
        compute='_compute_stock_alerts',
    )

    @api.depends('pashu_stock_qty', 'min_threshold', 'expiry_date')
    def _compute_stock_alerts(self):
        today = date.today()
        for rec in self:
            rec.is_low_stock = (
                rec.pashu_category in ('medicine', 'food')
                and rec.pashu_stock_qty <= rec.min_threshold
            )
            rec.is_expiring_soon = bool(
                rec.expiry_date and rec.expiry_date <= today + timedelta(days=14)
            )