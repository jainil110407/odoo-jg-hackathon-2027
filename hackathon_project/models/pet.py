from odoo import models, fields, api
from odoo.exceptions import ValidationError


class PashuPet(models.Model):
    _name = 'pashumitra.pet'
    _description = 'Pet Profile & Digital Health Card'
    _order = 'name asc'

    name = fields.Char(string='Pet Name', required=True)
    owner_id = fields.Many2one(
        'res.partner',
        string='Pet Parent',
        required=True,
        ondelete='cascade',
    )
    species = fields.Selection(
        [('dog', 'Dog'), ('cat', 'Cat')],
        string='Species',
        required=True,
        default='dog',
    )
    breed = fields.Char(string='Breed')
    age_months = fields.Integer(string='Age (Months)', default=0)
    weight_kg = fields.Float(string='Current Weight (kg)', default=0.0)
    allergies = fields.Text(string='Known Allergies')
    temperament = fields.Selection(
        [
            ('calm', 'Calm / Friendly'),
            ('anxious', 'Anxious / Reactive'),
        ],
        string='Temperament',
        required=True,
        default='calm',
    )
    photo = fields.Binary(string='Pet Photo')
    vaccine_certificate = fields.Binary(string='Vaccination Certificate')

    @api.constrains('weight_kg', 'age_months')
    def _check_positive_values(self):
        for rec in self:
            if rec.weight_kg < 0:
                raise ValidationError("Weight cannot be negative.")
            if rec.age_months < 0:
                raise ValidationError("Age cannot be negative.")