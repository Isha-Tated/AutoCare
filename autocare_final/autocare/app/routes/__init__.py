from . import assistant, auth, diagnostics, reports, services, vehicles

all_blueprints = [auth.bp, vehicles.bp, services.bp, diagnostics.bp, reports.bp, assistant.bp]
