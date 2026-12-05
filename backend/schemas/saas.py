import re
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class PlanCatalogoUpdate(BaseModel):
    nombre: Optional[str] = Field(default=None, min_length=2, max_length=60)
    descripcion: Optional[str] = Field(default=None, max_length=400)
    precio_mensual: Optional[float] = Field(default=None, ge=0)
    precio_anual: Optional[float] = Field(default=None, ge=0)
    descuento_anual_pct: Optional[int] = Field(default=None, ge=0, le=80)
    precio_sucursal_extra: Optional[float] = Field(default=None, ge=0)
    incluye_iva: Optional[bool] = None
    es_precio_provisional: Optional[bool] = None
    max_sucursales: Optional[int] = Field(default=None, ge=1, le=500)
    max_usuarios: Optional[int] = Field(default=None, ge=1, le=5000)
    max_clientes: Optional[int] = Field(default=None, ge=1, le=1000000)
    tiene_anuncios: Optional[bool] = None
    destacado: Optional[bool] = None
    caracteristicas: Optional[List[str]] = None
    orden: Optional[int] = Field(default=None, ge=0, le=100)
    activo: Optional[bool] = None


class AddonCatalogoUpdate(BaseModel):
    nombre: Optional[str] = Field(default=None, min_length=2, max_length=80)
    categoria: Optional[str] = Field(default=None, pattern="^(mensajeria|facturacion|capacidad|otro)$")
    descripcion: Optional[str] = Field(default=None, max_length=400)
    precio_mensual: Optional[float] = Field(default=None, ge=0)
    unidad_medida: Optional[str] = Field(default=None, max_length=60)
    cantidad_incluida: Optional[int] = Field(default=None, ge=0)
    incluye_iva: Optional[bool] = None
    es_precio_provisional: Optional[bool] = None
    compatible_con_planes: Optional[List[str]] = None
    orden: Optional[int] = Field(default=None, ge=0, le=100)
    activo: Optional[bool] = None


class AddonOrganizacionAssign(BaseModel):
    addon_codigo: str = Field(..., min_length=2, max_length=80)
    cantidad_contratada: int = Field(default=1, ge=1, le=100)
    estado: str = Field(default="activo", pattern="^(activo|pausado|agotado|cancelado)$")
    precio_pactado: Optional[float] = Field(default=None, ge=0)
    notas: Optional[str] = Field(default="", max_length=300)


class SaasRegistroRequest(BaseModel):
    """Payload de alta pública self-service en furgo.mx (/registro -> POST /api/saas/registro)."""

    organizacion_nombre: str = Field(..., min_length=2, max_length=100)
    subdominio: str = Field(..., min_length=3, max_length=42)
    nombre_propietario: str = Field(..., min_length=2, max_length=100)
    telefono: str = Field(..., min_length=10, max_length=25)
    email_propietario: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=8, max_length=128)
    pin_dueno: str = Field(default="1234", pattern=r"^\d{4}$")
    plan_codigo: str = Field(default="freemium", min_length=2, max_length=30)
    plan_nombre: Optional[str] = Field(default=None, max_length=40)
    ciclo_facturacion: str = Field(default="mensual", pattern="^(mensual|anual)$")
    addons_interes: List[str] = Field(default_factory=list, max_length=10)
    acepta_legales: bool = Field(...)
    acepto_terminos_en: Optional[str] = Field(default=None, max_length=64)
    version_terminos: str = Field(default="1.0", max_length=20)

    @field_validator("email_propietario")
    @classmethod
    def validar_email(cls, v: str) -> str:
        clean = (v or "").strip().lower()
        if not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$", clean):
            raise ValueError("Ingresa un correo electrónico válido.")
        return clean

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, v: str) -> str:
        digits = re.sub(r"\D", "", v or "")
        if len(digits) < 10:
            raise ValueError("El número de WhatsApp / teléfono debe contener al menos 10 dígitos.")
        return (v or "").strip()

    @field_validator("acepta_legales")
    @classmethod
    def validar_consentimiento_legal(cls, v: bool) -> bool:
        if v is not True:
            raise ValueError(
                "Debes aceptar el Aviso de Privacidad y los Términos y Condiciones de furgo.mx."
            )
        return True
