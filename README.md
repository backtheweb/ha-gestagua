# Gestagua Bluesphere per a Home Assistant

Integració no oficial que porta a Home Assistant la **telelectura horària** dels comptadors d'aigua intel·ligents gestionats per **Gestagua**. Són les mateixes dades que veus a l'oficina virtual [Bluesphere](https://bluesphereov.gestagua.es), a l'apartat *Contador Inteligente*.

Provada a Vidreres (Aiguaviva Parc) amb comptadors **Adimetering UWM15**. Hauria de funcionar a qualsevol municipi on Gestagua ofereixi Bluesphere amb telelectura.

## Què fa

- Importa el consum **hora a hora** com a estadística de llarga durada (`gestagua:water_<contracte>`, en m³). Pots fer-la servir al **tauler d'Energia → Aigua**.
- Recupera l'històric quan s'instal·la (per defecte, 365 dies).
- Crea aquests sensors:
  - Consum d'ahir, consum nocturn d'ahir (00–06 h) i consum horari mínim d'ahir (L).
  - Consum dels últims 7 dies (L).
  - Darrera telelectura i alarmes actives del comptador.
  - **Possible fuita** (binari): s'activa si el comptador té una alarma de fuita activa, o si totes les hores d'ahir van tenir consum per sobre d'un llindar (per defecte, 2 L/h).

⚠️ **Les dades arriben amb un dia de retard**: la plataforma rep les lectures d'un dia per l'altre. No és temps real, però va molt bé per veure tendències, consums nocturns i fuites.

📘 **Guia pas a pas (per a veïns sense experiència):** [docs/GUIA.md](docs/GUIA.md)

## Instal·lació

### HACS (recomanat)
1. HACS → ⋮ → *Repositoris personalitzats* → afegeix l'URL d'aquest repositori, categoria *Integració*.
2. Busca **Gestagua Bluesphere**, instal·la-la i reinicia Home Assistant.

### Manual
Copia la carpeta `custom_components/gestagua` a la carpeta `config/custom_components/` de Home Assistant i reinicia.

## Configuració

*Configuració → Dispositius i serveis → Afegeix integració → Gestagua Bluesphere*

- **Usuari o DNI** i **contrasenya**: els mateixos de l'oficina virtual Bluesphere. Si encara no hi tens compte, crea'l a la web (necessitaràs el número de contracte que surt a la factura).
- **Dies d'històric** que vols importar la primera vegada.

El llindar de fuita es canvia a *Configura* (opcions de la integració).

> La verificació en dos passos (2FA) de Bluesphere no és compatible. Si la tens activada, desactiva-la.

## Tauler d'Energia

*Configuració → Taulers → Energia → Aigua → Afegeix font d'aigua* → tria **Gestagua <contracte>**.

## Exemple d'avís de fuita

```yaml
alias: "Aigua: possible fuita"
triggers:
  - trigger: state
    entity_id: binary_sensor.water_meter_XXXX_possible_fuita
    to: "on"
actions:
  - action: notify.mobile_app_el_teu_mobil
    data:
      title: "💧 Possible fuita d'aigua"
      message: >
        Ahir no hi va haver cap hora sense consum (mínim
        {{ state_attr('binary_sensor.water_meter_XXXX_possible_fuita', 'yesterday_min_hourly_l') }} L/h).
        Revisa cisternes, aixetes i la vàlvula del termo.
```

## Privadesa

Les credencials es guarden només al teu Home Assistant. La integració parla directament amb l'API de Gestagua (`smartcloud.gestagua.es`), la mateixa que fa servir la web oficial. No desa ni mostra dades personals del contracte (IBAN, noms…).

## Avís

Projecte de la comunitat, sense cap relació amb Gestagua ni amb cap ajuntament. Si canvien l'API, pot deixar de funcionar.

---

## Castellano (resumen)

Integración no oficial para traer a Home Assistant la **telelectura horaria** de los contadores inteligentes de agua gestionados por **Gestagua** (oficina virtual Bluesphere).

- Importa el consumo **hora a hora** como estadística (tablero de Energía → Agua) y recupera el histórico.
- Crea sensores de consumo de ayer, consumo nocturno, consumo horario mínimo, últimos 7 días y alarmas, más un binario de **posible fuga**.
- Los datos llegan **con un día de retraso**.
- Se configura con el mismo usuario (DNI) y contraseña de Bluesphere. No admite la verificación en dos pasos.

Instalación: HACS → repositorios personalizados → esta URL (categoría *Integración*), o copia `custom_components/gestagua` a `config/custom_components/` y reinicia.
