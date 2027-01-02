from odoo import models, fields


class PashuRoom(models.Model):
    _name = 'pashumitra.room'
    _description = 'Consultation Room & Grooming Bay'
    _order = 'name asc'

    name = fields.Char(string='Room / Bay Name', required=True)
    room_type = fields.Selection(
        [
            ('consultation', 'Consultation Room'),
            ('grooming', 'Grooming Bay'),
        ],
        string='Room Type',
        required=True,
        default='consultation',
    )


class PashuKennel(models.Model):
    _name = 'pashumitra.kennel'
    _description = 'Boarding Kennel'
    _order = 'species asc, name asc'

    name = fields.Char(string='Kennel Code', required=True)
    species = fields.Selection(
        [
            ('dog', 'Dog Kennel'),
            ('cat', 'Cat Kennel'),
        ],
        string='Allowed Species',
        required=True,
        default='dog',
    )