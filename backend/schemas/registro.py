import re
from typing import Optional
from pydantic import BaseModel, Field, field_validator, model_validator

from backend.services.cuotas import PLANES_CUOTAS, normalizar_nombre_plan

_EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
_HORA_REGEX = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
_PIN_REGEX = re.compile(r"^\d{4,6}$")


class PublicRegistrationRequest(BaseModel):
    """
    Esquema Pydantic de validación estricta para el registro público self-service
    de nuevas estéticas caninas en furgo.mx (Tarea 3.2).
    """

    nombre_estetica: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Nombre comercial de la estética canina",
    )
    nombre_dueno: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Nombre completo del dueño o administrador principal",
    )
    email_propietario: str = Field(
        ...,
        min_length=5,
        max_length=160,
        description="Correo corporativo del propietario para iniciar sesión",
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Contraseña corporativa (mínimo 8 caracteres)",
    )
    confirmar_password: Optional[str] = Field(
        default=None,
        max_length=128,
        description="Confirmación opcional de contraseña",
    )
    pin_dueno: str = Field(
        ...,
        min_length=4,
        max_length=6,
        description="PIN numérico de 4 a 6 dígitos para reloj checador y autorizaciones de supervisor",
    )
    plan: str = Field(
        default="Freemium",
        description="Plan seleccionado: Freemium, Básico, Pro o Enterprise",
    )
    nombre_sucursal: str = Field(
        default="Sucursal Matriz",
        min_length=2,
        max_length=100,
        description="Nombre de la sucursal matriz inicial",
    )
    direccion_sucursal: Optional[str] = Field(
        default="",
        max_length=250,
        description="Dirección o ciudad de la sucursal matriz",
    )
    telefono_sucursal: Optional[str] = Field(
        default="",
        max_length=30,
        description="Teléfono o WhatsApp de la sucursal matriz",
    )
    estilistas_iniciales: int = Field(
        default=2,
        ge=1,
        le=20,
        description="Cantidad inicial de estilistas activos en la plantilla semanal",
    )
    hora_apertura: str = Field(
        default="09:00",
        description="Hora de apertura base (HH:MM)",
    )
    hora_cierre: str = Field(
        default="18:00",
        description="Hora de cierre base (HH:MM)",
    )
    acepta_terminos: bool = Field(
        ...,
        description="Consentimiento expreso de Términos de Servicio y Aviso de Privacidad",
    )

    @field_validator("nombre_estetica", "nombre_dueno", "nombre_sucursal")
    @classmethod
    def _strip_required_text(cls, value: str) -> str:
        clean = " ".join((value or "").strip().split())
        if len(clean) < 2:
            raise ValueError("Debe contener al menos 2 caracteres válidos.")
        return clean

    @field_validator("direccion_sucursal", "telefono_sucursal")
    @classmethod
    def _strip_optional_text(cls, value: Optional[str]) -> str:
        return (value or "").strip()

    @field_validator("email_propietario")
    @classmethod
    def _validate_email(cls, value: str) -> str:
        clean = (value or "").strip().lower()
        if not _EMAIL_REGEX.match(clean):
            raise ValueError("Ingresa un correo electrónico válido (ej. hola@tuestetica.mx).")
        return clean

    @field_validator("password")
    @classmethod
    def _validate_password(cls, value: str) -> str:
        pwd = value or ""
        if len(pwd.strip()) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres.")
        return pwd

    @field_validator("pin_dueno")
    @classmethod
    def _validate_pin(cls, value: str) -> str:
        clean = (value or "").strip()
        if not _PIN_REGEX.match(clean):
            raise ValueError("El PIN de supervisor debe contener entre 4 y 6 dígitos numéricos.")
        return clean

    @field_validator("plan")
    @classmethod
    def _validate_plan(cls, value: str) -> str:
        plan_norm = normalizar_nombre_plan(value or "Freemium")
        if plan_norm not in PLANES_CUOTAS:
            validos = ", ".join(PLANES_CUOTAS.keys())
            raise ValueError(f"Plan no válido. Opciones disponibles: {validos}.")
        return plan_norm

    @field_validator("hora_apertura", "hora_cierre")
    @classmethod
    def _validate_hora(cls, value: str) -> str:
        clean = (value or "").strip()
        # Aceptar también HH:MM:SS y normalizar a HH:MM
        if len(clean) == 8 and clean.count(":") == 2:
            clean = clean[:5]
        if not _HORA_REGEX.match(clean):
            raise ValueError("El horario debe usar formato 24 horas HH:MM (ej. 09:00).")
        return clean

    @field_validator("acepta_terminos")
    @classmethod
    def _validate_terminos(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError(
                "Debes aceptar los Términos de Servicio y el Aviso de Privacidad para crear tu cuenta."
            )
        return True

    @model_validator(mode="after")
    def _validate_cross_fields(self) -> "PublicRegistrationRequest":
        if self.confirmar_password is not None and self.password != self.confirmar_password:
            raise ValueError("Las contraseñas no coinciden.")

        ap_h, ap_m = map(int, self.hora_apertura.split(":"))
        ci_h, ci_m = map(int, self.hora_cierre.split(":"))
        if (ci_h * 60 + ci_m) <= (ap_h * 60 + ap_m):
            raise ValueError("La hora de cierre debe ser posterior a la hora de apertura.")

        return self
