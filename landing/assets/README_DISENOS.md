# Espacios Reservados para tus Diseños Propios — `furgo.mx`

El sitio comercial de `furgo.mx` detecta automáticamente tus diseños personalizados en cuanto los guardas dentro de `landing/assets/custom/` con estos nombres exactos (sin tocar HTML ni CSS):

| Slot en la web | Archivo esperado | Proporción | Medida recomendada | Uso |
| :--- | :--- | :---: | :---: | :--- |
| **Escaparate Principal (Home)** | `landing/assets/custom/hero-showcase.webp` | `16:9` | `1600 × 900 px` | Arte principal de marca / campaña |
| **Vista del CRM (Home)** | `landing/assets/custom/crm-preview.webp` | `16:10` | `1440 × 900 px` | Captura estilizada de Agenda / Expediente Canino |
| **Móvil y Tarjeta Lealtad QR (Home)** | `landing/assets/custom/mobile-showcase.webp` | `4:5` | `960 × 1200 px` | Composición vertical para móvil / QR |
| **Visual de Bienvenida (`/registro`)** | `landing/assets/custom/registro-visual.webp` | `4:3` | `1200 × 900 px` | Gráfico de apoyo en la pantalla de registro |

> Mientras no exista el archivo dentro de `landing/assets/custom/`, el sitio muestra automáticamente las fotografías editoriales base (`heeler-hero.jpg`, `heeler-banner.jpg`, `testdrive-abstract.jpg`) para que nunca haya espacios rotos.
