# furgo.mx

Plataforma CRM SaaS multi-sucursal para la gestión integral de peluquerías caninas y centros de estética de mascotas.

## Estructura del Proyecto

- `backend/`: API FastAPI y servicios de servidor.
- `frontend/`: Aplicación web cliente (CRM operativo y Consola Super Admin).
- `landing/`: Landing page comercial de furgo.mx (servida en `/landing`).

## Versión Actual

- `v0.6.0` - Registro público *self-service* transaccional (`POST /api/saas/registro`, verificación en vivo de subdominio, rollback automático, consentimiento legal LFPDPPP y auto-login 1-Click al CRM — Tarea 3.2), construido sobre el blindaje OWASP / NIST / ISO 27001 (`v0.5.5`), sitio web comercial Blue Heeler (`v0.5.4`), catálogo dinámico de planes/add-ons (`v0.5.3`), Google AdSense Freemium (`v0.5.2`), RBAC (`v0.5.1`) y cuotas (`v0.5.0`). Consulta [CHANGELOG.md](./CHANGELOG.md) para el historial completo de versiones.
