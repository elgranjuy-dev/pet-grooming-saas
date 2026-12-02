# furgo.mx

Plataforma CRM SaaS multi-sucursal para la gestión integral de peluquerías caninas y centros de estética de mascotas.

## Estructura del Proyecto

- `backend/`: API FastAPI y servicios de servidor.
- `frontend/`: Aplicación web cliente (CRM operativo y Consola Super Admin).
- `landing/`: Landing page comercial de furgo.mx (servida en `/landing`).

## Versión Actual

- `v0.5.5` - Plataforma multi-tenant furgo.mx endurecida bajo OWASP Top 10, NIST SP 800-63B e ISO 27001 (JWT criptográfico Super Admin, PBKDF2-HMAC-SHA256 600k iteraciones, rate limiting anti-fuerza bruta, CORS/headers OWASP, anti-XSS y migración RLS), sitio web comercial Blue Heeler con `/registro` y legales (Tarea 3.1B), catálogo dinámico de planes/add-ons (Tarea 3.1), Google AdSense Freemium (Tarea 2.4), RBAC (Tarea 2.2) y cuotas (Tarea 2.3). Consulta [CHANGELOG.md](./CHANGELOG.md) para el historial completo de versiones.
