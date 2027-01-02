{
    "name": "PashuMitra - Pet Care & Veterinary Clinic Management",
    "version": "20.0.1.1.0",
    "summary": "Pet parent, veterinary, grooming, boarding and pharmacy management",
    "category": "Services",
    "author": "PashuMitra Hackathon Team",
    "license": "LGPL-3",
    "depends": ["base", "hr", "product", "mail"],
    "data": [
        "security/pashumitra_groups.xml",
        "security/ir.access.csv",
        "data/invoice_sequence.xml",
        "data/cron_reminders.xml",
        "views/pashumitra_views.xml",
        "views/pashumitra_frontend.xml"
    ],
    "demo": ["data/demo.xml"],
    "installable": True,
    "application": True
}
