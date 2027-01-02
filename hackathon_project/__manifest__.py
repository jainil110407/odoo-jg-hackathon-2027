{
    "name": "PashuMitra - Pet Care & Veterinary Clinic Management",
    "version": "20.0.1.0.1",
    "summary": "Pet parent, veterinary, grooming, boarding and pharmacy management",
    "category": "Services",
    "author": "PashuMitra Hackathon Team",
    "license": "LGPL-3",
    "depends": [
        "base",
        "hr",
        "product",
        "mail",
    ],
    "data": [
        "security/ir.access.csv",
        "data/cron_reminders.xml",
        "views/pashumitra_views.xml",
    ],
    /*
     * demo.xml is intentionally not loaded yet. It currently contains
     * records/fields from an earlier model revision and is incompatible
     * with the canonical pashumitra.* models. Re-enable only after it has
     * been migrated and tested against the current model definitions.
     */
    "installable": True,
    "application": True,
}
