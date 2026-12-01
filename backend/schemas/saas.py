from typing import List, Optional
from pydantic import BaseModel, Field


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
