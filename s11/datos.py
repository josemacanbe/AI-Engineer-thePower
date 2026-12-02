"""Catálogo y fichas ficticias. Los SKU enlazan con el catálogo de la S4."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Ficha:
    id: str
    sku: str
    texto: str
    hechos: dict[str, str] = field(default_factory=dict)
    vigente: bool = True


CATALOGO = (
    Ficha("CAT-BT500", "BT-500", "Batería Varta 60 Ah para Seat, VW y Skoda. Precio 89,00 €.",
          {"precio": "89,00 €"}),
    Ficha("CAT-BT500-HIST", "BT-500", "Ficha antigua sobre compatibilidad Start-Stop.",
          {"start_stop": "Sí admite Start-Stop"}, vigente=False),
    Ficha("CAT-BT550", "BT-550", "Batería EFB de 60 Ah para Start-Stop.",
          {"start_stop": "Sí admite Start-Stop", "precio": "119,00 €"}),
    Ficha("CAT-PF102", "PF-102", "Pastillas Ferodo para Seat Ibiza 2012-2017. Precio 29,90 €.",
          {"precio": "29,90 €"}),
    Ficha("CAT-FH330", "FH-330", "Filtro de habitáculo de carbón activo. Precio 19,90 €.",
          {"precio": "19,90 €"}),
)

# Un snapshot local representa una segunda fuente autorizada, como la API de un proveedor.
PROVEEDOR = (
    Ficha("PROV-BT500", "BT-500", "Ficha técnica Varta de la referencia BT-500.",
          {"start_stop": "No admite Start-Stop"}),
)
