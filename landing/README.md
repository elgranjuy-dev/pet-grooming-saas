# furgo.mx — Sitio Web Comercial, Registro Self-Service y Legales (Blue Heeler × Editorial)

Sitio web comercial estático e independiente de **furgo.mx** para promocionar, cotizar y dar de alta nuevas estéticas caninas en modalidad *self-service*. Diseñado con paleta inspirada en el **Australian Cattle Dog (Blue Heeler)** (blanco escarcha, gris merle, azul acero/cobalto, negro máscara y acento cobrizo) e interacciones editoriales inspiradas en **Kern Society** y **Light & Shade**.

**Versión sincronizada:** `v0.6.1` · **Estado:** Base implementada (pendiente revisión visual final de Luis — Tarea `3.1B`).

---

## Estructura de Archivos

- `index.html` — Portada comercial HTML5 semántica, fuentes variables (`Roboto Flex`, `Fraunces`, `Recursive`), metadatos SEO/OpenGraph, JSON-LD, Test Drive interactivo, calculadora ROI, galería con 4 espacios reservados para diseños propios (`#disenos`), planes (`Freemium`, `Básico`, `Pro`, `Enterprise`) y complementos (*Add-ons*) hidratados en vivo desde `GET /api/saas/planes`.
- `registro.html` y `js/registro.js` — Pantalla de registro *self-service* conectada al flujo transaccional de `v0.6.0`:
  - Consulta planes/add-ons desde `GET /api/saas/planes` (soporta preselección `?plan=...&billing=anual|mensual`).
  - Valida disponibilidad de subdominio y correo en tiempo real contra `GET /api/saas/registro/disponibilidad` (con sugerencias clicables).
  - Ejecuta el alta atómica en `POST /api/saas/registro` (consentimiento LFPDPPP con *timestamp* ISO-8601, manejo de errores `409`/`422`/`429`) y realiza **auto-login 1-Click** hacia `/`.
- `privacidad.html` — Aviso de Privacidad Integral (LFPDPPP México: roles Responsable/Encargado, declaración de cookies de Google AdSense exclusivamente en Freemium y derechos ARCO).
- `terminos.html` — Términos y Condiciones SaaS México.
- `css/styles.css` — Sistema de diseño en Vanilla CSS (mobile-first, paleta Blue Heeler).
- `js/main.js` — Configuración centralizada (`SITE_CONFIG`) y módulos interactivos (wordmark variable reactivo al cursor, Test Drive con nombre personalizado, calculadora ROI, configurador dinámico de planes/add-ons, carga automática de diseños propios en `data-design-slot`, FAQ, WhatsApp y modal de acceso por subdominio).
- `assets/` — Fotografías editoriales base (`heeler-hero.jpg`, `heeler-banner.jpg`, `testdrive-abstract.jpg`), guía de slots propios (`README_DISENOS.md`) y carpeta `custom/` para reemplazo automático sin tocar código.

---

## Espacios Reservados para Diseños Propios (`assets/custom/`)

Consulta [assets/README_DISENOS.md](./assets/README_DISENOS.md) para medidas y proporciones exactas de los 4 slots automáticos:
1. `landing/assets/custom/hero-showcase.webp` (`16:9` · `1600 × 900 px`)
2. `landing/assets/custom/crm-preview.webp` (`16:10` · `1440 × 900 px`)
3. `landing/assets/custom/mobile-showcase.webp` (`4:5` · `960 × 1200 px`)
4. `landing/assets/custom/registro-visual.webp` (`4:3` · `1200 × 900 px`)

---

## Configuración Rápida antes de Publicar

Edita el bloque `SITE_CONFIG` al inicio de `js/main.js`:

```js
const SITE_CONFIG = {
  brandName: 'furgo.mx',
  whatsappNumber: '5215512345678',      // Tu WhatsApp real (código país + número sin "+")
  portalDomain: 'furgo.mx',             // Dominio base para subdominios de clientes
  crmGeneralUrl: 'https://app.furgo.mx',
  demoWebhookUrl: '',                   // Opcional: webhook (Make, n8n, Formspree o tu API)
};
```

---

## Cómo Verlo en Local y Desplegarlo

- **Junto con el CRM y API (FastAPI en local):** ejecuta `./iniciar_local.sh` en la raíz del repositorio. Queda servido en el puerto **`8001`**:
  - Sitio comercial: `http://127.0.0.1:8001/landing/`
  - Registro *self-service*: `http://127.0.0.1:8001/registro` (redirige 307 a `/landing/registro.html`)
  - Aviso de privacidad: `http://127.0.0.1:8001/privacidad`
  - Términos y condiciones: `http://127.0.0.1:8001/terminos`
- **Despliegue independiente en la nube:** publica la carpeta `landing/` en Vercel o Cloudflare Pages apuntando a `furgo.mx` (y `www.furgo.mx`), mientras `app.furgo.mx` sirve `frontend/` y `api.furgo.mx` sirve `backend/`. Ver detalles completos en [docs/GUIA_MIGRACION_NUBE.md](../docs/GUIA_MIGRACION_NUBE.md).
