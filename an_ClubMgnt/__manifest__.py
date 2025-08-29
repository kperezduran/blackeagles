# -*- coding: utf-8 -*-
{
    'name': 'NET-EASY Club Management',
    'category': 'Website/Website',
    'sequence': 200,
    'website': '',
    'summary': '',
    'version': '1.0',
    'description': "",
    'depends': ['website_event_sale', 'website_sale', 'theme_prime'],
    'data': [
        'views/club_views.xml',
        'views/website_templates.xml',
        'views/club_registration.xml',
        'views/club_menu.xml',
        'views/layout_template.xml',
        'views/portal_templates.xml',
        'views/club_variant_templates.xml',

        'security/ir.model.access.csv',
    ],
    'assets': {
        'web.assets_frontend': [
            'an_ClubMgnt/static/src/css/custom.css',
            'an_ClubMgnt/static/src/js/event.js',
            'an_ClubMgnt/static/src/js/variant_equipement.js',
            'an_ClubMgnt/static/src/xml/registration.xml',
        ],
    },
}