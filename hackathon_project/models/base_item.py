from odoo import fields, models

class HackathonBaseItem(models.Model):
    _name = "hackathon.base.item"
    _description = "Hackathon Base Item"

    name = fields.Char(string="Title", required=True)
    state = fields.Selection(
        [("draft", "Draft"), ("done", "Done")],
        default="draft",
        required=True,
    )