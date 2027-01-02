import logging
from urllib.parse import quote_plus

from odoo.addons.web.controllers.home import Home
from odoo.http import request, route

_logger = logging.getLogger(__name__)


class PashuMitraFrontend(Home):

    def _get_frontend_context(self, **kw):
        env = request.env

        pets_count = env['pashumitra.pet'].sudo().search_count([])
        team = env['hr.employee'].sudo().search(
            [('pashu_role', 'in', ('vet', 'groomer', 'staff'))],
            order='pashu_role asc, name asc',
            limit=8,
        )
        rooms_count = env['pashumitra.room'].sudo().search_count([])
        kennels = env['pashumitra.kennel'].sudo().search([])
        pharmacy_items = env['product.template'].sudo().search(
            [('pashu_category', 'in', ('medicine', 'food'))],
            order='pashu_category asc, name asc',
            limit=8,
        )
        service_products = env['product.template'].sudo().search(
            [('pashu_category', '=', 'service')],
            order='list_price asc, name asc',
        )

        dog_kennels = len([k for k in kennels if k.species == 'dog'])
        cat_kennels = len([k for k in kennels if k.species == 'cat'])

        return {
            'pets_count': pets_count,
            'team': team,
            'team_count': len(team),
            'rooms_count': rooms_count,
            'kennels_count': len(kennels),
            'dog_kennels': dog_kennels,
            'cat_kennels': cat_kennels,
            'pharmacy_items': pharmacy_items,
            'pharmacy_count': len(pharmacy_items),
            'service_products': service_products,
            'booked': kw.get('booked') == '1',
            'booked_pet': kw.get('pet', ''),
            'booked_owner': kw.get('owner', ''),
            'booked_error': kw.get('error', ''),
            'csrf_token': request.csrf_token(),
            'is_logged_in': bool(request.session.uid),
        }

    @route(['/', '/pashumitra'], type='http', auth='public', sitemap=False)
    def index(self, s_action=None, db=None, **kw):
        if not request.db:
            return request.redirect_query('/web/database/selector', query=request.params)
        values = self._get_frontend_context(**kw)
        return request.render('hackathon_project.pashumitra_frontend_home', values)

    @route('/pashumitra/book', type='http', auth='public', methods=['POST'], csrf=True)
    def book_enquiry(self, **post):
        owner_name = (post.get('owner_name') or '').strip()
        phone = (post.get('phone') or '').strip()
        email = (post.get('email') or '').strip()
        pet_name = (post.get('pet_name') or '').strip()
        species = post.get('species') if post.get('species') in ('dog', 'cat') else 'dog'
        breed = (post.get('breed') or '').strip()
        temperament = post.get('temperament') if post.get('temperament') in ('calm', 'anxious') else 'calm'
        service = (post.get('service') or 'Vet Consultation').strip()
        notes = (post.get('notes') or '').strip()

        if not owner_name or not pet_name or not phone:
            msg = quote_plus('Please enter your name, phone number, and pet name.')
            return request.redirect(f'/pashumitra?error={msg}#book')

        try:
            env = request.env
            Partner = env['res.partner'].sudo()
            Pet = env['pashumitra.pet'].sudo()

            partner_vals = {
                'name': owner_name,
                'phone': phone,
                'pashu_stage': 'enquiry',
                'enquiry_source': 'walkin',
                'comment': f"Online booking enquiry — Service: {service}" + (f"\nNotes: {notes}" if notes else ""),
            }
            if email:
                partner_vals['email'] = email

            partner = Partner.create(partner_vals)
            Pet.create({
                'name': pet_name,
                'owner_id': partner.id,
                'species': species,
                'breed': breed or False,
                'temperament': temperament,
            })
        except Exception as exc:
            _logger.exception("PashuMitra online booking failed: %s", exc)
            msg = quote_plus('Could not save your booking right now. Please try again.')
            return request.redirect(f'/pashumitra?error={msg}#book')

        return request.redirect(
            f"/pashumitra?booked=1&pet={quote_plus(pet_name)}&owner={quote_plus(owner_name)}#book"
        )
