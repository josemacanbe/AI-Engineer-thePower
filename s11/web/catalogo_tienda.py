"""Catálogo amplio de Recambios Pepito SL para el laboratorio de RAG.

Ficticio. Incluye a propósito las trampas que vemos en clase:
- fichas obsoletas que parecen buenas (el texto no avisa, solo los metadatos),
- SKU vecinos que se parecen mucho,
- fichas que no cubren el dato que preguntan,
- dos fichas vigentes que se contradicen.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Ficha:
    id: str
    sku: str
    nombre: str
    categoria: str
    texto: str
    hechos: dict[str, str] = field(default_factory=dict)
    vigente: bool = True
    fecha: str = "2026-10"
    fuente: str = "catálogo"

    def como_texto(self) -> str:
        """Lo que guardaría un RAG normal: texto plano, sin vigencia ni fecha."""
        datos = ". ".join(f"{NOMBRES_CAMPO.get(k, k)}: {v}" for k, v in self.hechos.items())
        return f"{self.sku} · {self.nombre}. {self.texto} {datos}."


NOMBRES_CAMPO = {
    "precio": "Precio",
    "stock": "Stock",
    "garantia": "Garantía",
    "start_stop": "Start-Stop",
    "compatible": "Compatible con",
    "homologada": "Homologación",
}

IBIZA = "Seat Ibiza 2012-2017, VW Polo 2010-2017, Skoda Fabia 2010-2014"
LEON = "Seat León 2013-2020, VW Golf VII, Skoda Octavia III"


def F(id, sku, nombre, cat, texto, vigente=True, fecha="2026-10", **hechos):
    return Ficha(id, sku, nombre, cat, texto, hechos, vigente, fecha)


CATALOGO = (
    # ---------------- Baterías ----------------
    F("CAT-BT400", "BT-400", "Batería Varta 45 Ah", "Baterías",
      "Batería de arranque para utilitarios pequeños. Si el coche no arranca por las mañanas.",
      precio="64,00 €", stock="7 uds", garantia="2 años", compatible="Seat Mii, VW Up, Skoda Citigo"),
    F("CAT-BT500", "BT-500", "Batería Varta 60 Ah", "Baterías",
      "Batería de arranque para turismos. Si el coche no arranca o la batería tiene más de cinco años.",
      precio="89,00 €", stock="4 uds", garantia="2 años", compatible=IBIZA),
    F("CAT-BT500-2019", "BT-500", "Batería Varta 60 Ah", "Baterías",
      "Batería de arranque para turismos. Apta para sistemas Start-Stop.",
      vigente=False, fecha="2019-03", precio="79,00 €", start_stop="Sí admite Start-Stop"),
    F("CAT-BT550", "BT-550", "Batería Varta EFB 60 Ah Start-Stop", "Baterías",
      "Batería EFB para coches con sistema Start-Stop. Aguanta muchos más arranques.",
      precio="119,00 €", stock="6 uds", garantia="3 años", start_stop="Sí admite Start-Stop", compatible=IBIZA),
    F("CAT-BT700", "BT-700", "Batería Varta AGM 70 Ah", "Baterías",
      "Batería AGM para coches con Start-Stop y mucho consumo eléctrico.",
      precio="169,00 €", stock="2 uds", garantia="3 años", start_stop="Sí admite Start-Stop", compatible=LEON),

    # ---------------- Frenos ----------------
    F("CAT-PF101", "PF-101", "Pastillas de freno delanteras Brembo", "Frenos",
      "Para cuando el coche tarda en frenar o chirría al frenar.",
      precio="39,90 €", stock="12 uds", garantia="2 años", compatible=IBIZA),
    F("CAT-PF102", "PF-102", "Pastillas de freno delanteras Ferodo", "Frenos",
      "Opción económica para frenos delanteros.",
      precio="29,90 €", stock="3 uds", garantia="2 años", compatible=IBIZA),
    F("CAT-PF102-2022", "PF-102", "Pastillas de freno delanteras Ferodo", "Frenos",
      "Opción económica para frenos delanteros. Oferta de temporada.",
      vigente=False, fecha="2022-05", precio="24,90 €", stock="20 uds"),
    F("CAT-PF120", "PF-120", "Pastillas de freno delanteras Ferodo", "Frenos",
      "Opción económica para frenos delanteros de compactos.",
      precio="34,90 €", stock="5 uds", garantia="2 años", compatible=LEON),
    F("CAT-PF201", "PF-201", "Pastillas de freno traseras Bosch", "Frenos",
      "Pastillas para frenos traseros de disco.",
      precio="24,50 €", stock="0 uds", garantia="2 años", compatible=IBIZA),
    F("CAT-DF110", "DF-110", "Discos de freno delanteros Brembo (par)", "Frenos",
      "Cuando el volante o el pedal vibran al frenar.",
      precio="74,00 €", stock="6 uds", garantia="2 años", compatible=IBIZA),
    F("CAT-DF115", "DF-115", "Discos de freno delanteros Brembo (par)", "Frenos",
      "Cuando el volante o el pedal vibran al frenar. Diámetro 312 mm.",
      precio="98,00 €", stock="3 uds", garantia="2 años", compatible=LEON),
    F("CAT-LF050", "LF-050", "Líquido de frenos DOT 4 Bosch 1 L", "Frenos",
      "Se cambia cada dos años. Si el pedal de freno está esponjoso.",
      precio="11,90 €", stock="25 uds"),

    # ---------------- Filtros ----------------
    F("CAT-FA310", "FA-310", "Filtro de aceite Mann", "Filtros",
      "Se cambia en cada revisión junto con el aceite.",
      precio="9,95 €", stock="30 uds", compatible="Seat Ibiza 1.2 TSI, VW Polo 1.2 TSI"),
    F("CAT-FA311", "FA-311", "Filtro de aceite Mann", "Filtros",
      "Se cambia en cada revisión junto con el aceite. Motores 1.4 y 1.5 TSI.",
      precio="11,50 €", stock="14 uds", compatible="Seat León 1.4 TSI, VW Golf 1.4 TSI"),
    F("CAT-FA320", "FA-320", "Filtro de aire Mann", "Filtros",
      "Si el motor pierde fuerza o gasta más de lo normal.",
      precio="14,50 €", stock="18 uds", compatible="Seat Ibiza y VW Polo 1.0-1.2 TSI"),
    F("CAT-FH330", "FH-330", "Filtro de habitáculo de carbón activo", "Filtros",
      "Quita los malos olores del aire acondicionado y el polen.",
      precio="19,90 €", stock="9 uds", compatible="Seat, VW y Skoda"),
    F("CAT-FC340", "FC-340", "Filtro de combustible Bosch diésel", "Filtros",
      "Para motores TDI. Si el coche da tirones o le cuesta arrancar en frío.",
      precio="27,80 €", stock="8 uds", garantia="1 año", compatible="Seat Ibiza 1.6 TDI, Seat León 1.6 TDI"),

    # ---------------- Aceite ----------------
    F("CAT-AC530", "AC-530", "Aceite Castrol Edge 5W-30 5 L", "Aceite",
      "Aceite sintético para motores de gasolina y diésel con especificación VW 504/507.",
      precio="49,90 €", stock="22 uds", compatible="Grupo VW con plan de mantenimiento LongLife"),
    F("CAT-AC530-2021", "AC-530", "Aceite Castrol Edge 5W-30 5 L", "Aceite",
      "Aceite sintético para motores de gasolina y diésel.",
      vigente=False, fecha="2021-01", precio="39,90 €"),
    F("CAT-AC540", "AC-540", "Aceite Mobil Super 3000 5W-40 5 L", "Aceite",
      "Aceite sintético para motores sin plan LongLife.",
      precio="42,50 €", stock="15 uds", compatible="Gasolina y diésel sin filtro de partículas"),

    # ---------------- Encendido ----------------
    F("CAT-BJ610", "BJ-610", "Bujías NGK iridio (juego de 4)", "Encendido",
      "Si el motor tiembla al ralentí o falla al acelerar.",
      precio="44,00 €", stock="10 uds", garantia="2 años", compatible="Seat Ibiza 1.0 y 1.2 TSI"),
    F("CAT-BJ620", "BJ-620", "Bujías Bosch platino (juego de 4)", "Encendido",
      "Opción económica para motores de gasolina.",
      precio="29,00 €", stock="12 uds", compatible="Seat León 1.4 TSI, VW Golf 1.4 TSI"),

    # ---------------- Visibilidad ----------------
    F("CAT-ES710", "ES-710", "Escobillas Bosch Aerotwin 600/400", "Visibilidad",
      "Si el limpiaparabrisas deja rayas o hace ruido.",
      precio="26,90 €", stock="16 uds", compatible="Seat Ibiza 2012-2017"),
    F("CAT-ES720", "ES-720", "Escobillas Bosch Aerotwin 650/475", "Visibilidad",
      "Si el limpiaparabrisas deja rayas o hace ruido.",
      precio="29,90 €", stock="9 uds", compatible="Seat León 2013-2020"),
    F("CAT-LH910", "LH-910", "Lámpara halógena H7 Philips (par)", "Visibilidad",
      "Bombilla de faro principal. Luz más blanca que la de serie.",
      precio="18,90 €", stock="40 uds", homologada="Homologada para circular", compatible="Faros H7"),
    F("CAT-LH920", "LH-920", "Lámpara halógena H4 Osram (par)", "Visibilidad",
      "Bombilla de faro de doble filamento.",
      precio="15,90 €", stock="35 uds", homologada="Homologada para circular", compatible="Faros H4"),
    F("CAT-LH930", "LH-930", "Kit LED H7 6000 K", "Visibilidad",
      "Kit de bombillas LED para faro principal. Luz blanca muy intensa.",
      precio="59,00 €", stock="11 uds", compatible="Faros H7"),

    # ---------------- Suspensión ----------------
    F("CAT-AM810", "AM-810", "Amortiguadores delanteros Monroe (par)", "Suspensión",
      "Si el coche rebota, se inclina mucho en las curvas o gasta mal las ruedas.",
      precio="54,00 €", stock="4 uds", garantia="2 años", compatible=IBIZA),
    F("CAT-AM810-WEB", "AM-810", "Amortiguadores delanteros Monroe (par)", "Suspensión",
      "Precio publicado en la web de la tienda.",
      precio="59,00 €"),
    F("CAT-AM820", "AM-820", "Amortiguadores traseros Monroe (par)", "Suspensión",
      "Si el coche rebota al pasar por baches.",
      precio="48,00 €", stock="5 uds", garantia="2 años", compatible=IBIZA),

    # ---------------- Distribución ----------------
    F("CAT-CD950", "CD-950", "Kit de distribución Gates", "Distribución",
      "Correa, tensor y rodillo. Se cambia según el plan de mantenimiento, normalmente cada 120.000 km.",
      precio="139,00 €", stock="3 uds", garantia="2 años", compatible="Seat Ibiza 1.2 TSI"),
    F("CAT-CD951", "CD-951", "Kit de distribución Gates con bomba de agua", "Distribución",
      "Correa, tensor, rodillo y bomba de agua. Recomendado si se cambia la distribución.",
      precio="189,00 €", stock="2 uds", garantia="2 años", compatible="Seat Ibiza 1.2 TSI"),
)

# Segunda fuente autorizada (en una tienda real, la API del fabricante o del distribuidor).
PROVEEDOR = (
    F("PROV-BT500", "BT-500", "Ficha técnica Varta BT-500", "Proveedor",
      "Batería convencional de plomo-ácido.", start_stop="No admite Start-Stop"),
    F("PROV-AM810", "AM-810", "Tarifa Monroe AM-810", "Proveedor",
      "Tarifa vigente del distribuidor.", precio="59,00 €"),
    F("PROV-LH930", "LH-930", "Ficha técnica del kit LED H7", "Proveedor",
      "Kit LED de sustitución.", homologada="No homologada para circular por vía pública"),
    F("PROV-PF201", "PF-201", "Disponibilidad Bosch PF-201", "Proveedor",
      "Reposición del distribuidor.", stock="Sin stock en tienda, el distribuidor sirve en 3 días"),
)

PROVEEDOR = tuple(Ficha(f.id, f.sku, f.nombre, f.categoria, f.texto, f.hechos, True, f.fecha, "proveedor")
                  for f in PROVEEDOR)

PEDIDOS = {
    "PP-1001": "Enviado. Llega el jueves. Contiene PF-102 Pastillas Ferodo.",
    "PP-1002": "Preparando. Llega el lunes. Contiene BT-500 Batería Varta.",
    "PP-0987": "Entregado el 20 de octubre. Contenía FA-310 Filtro de aceite.",
}
