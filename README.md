# EET SolMate (local) für Home Assistant

Liest einen EET SolMate direkt im Heimnetz über die REST-API aus, ohne EET-Cloud und ohne Passwort.

## Installation über HACS

1. HACS > Menü oben rechts > Benutzerdefinierte Repositories.
2. `https://github.com/matthiaskrt/ha-eet-solmate-local` als Typ "Integration" hinzufügen.
3. "EET SolMate (local)" herunterladen und Home Assistant neu starten.
4. Einstellungen > Geräte & Dienste > Integration hinzufügen > "EET SolMate (local)".

## Manuelle Installation

1. Den Ordner `custom_components/solmate_local` nach `/config/custom_components/solmate_local` kopieren.
2. Home Assistant neu starten.
3. Einstellungen > Geräte & Dienste > Integration hinzufügen > "EET SolMate (local)".
4. IP-Adresse des SolMate eingeben, Port 5825 lassen.

Vergib im Router eine feste IP-Adresse. Namen mit `.local` funktionieren nicht in jeder Installation.

## Entitäten

- Leistung: PV gesamt, PV-Eingang 1 und 2, Einspeisung, Akkufluss, Laden, Entladen, Netzladung
- Akkustand, Temperatur, Betriebsmodus, Daten gültig
- Energiezähler (kWh) für das Energie-Dashboard: PV, Einspeisung, Akku geladen, Akku entladen, Netzladung

Der Akkufluss ist beim Laden negativ und beim Entladen positiv.
Die API liefert keine Zählerstände. Die Integration berechnet sie aus der Leistung, beginnend bei 0. Längere Ausfälle werden nicht mitgezählt.
Der MPP-Ausgangsstrom ist vorhanden, aber zunächst deaktiviert.

## Aktionen

`set_charging_wattage`, `clear_charging_wattage`, `set_charging_profile` und `clear_charging_profile` steuern das Laden aus dem Netz. Sie ändern Einstellungen am Gerät. Der zulässige Höchstwert ist nicht dokumentiert.

Inoffizielles Projekt, nicht mit EET verbunden.

## Lizenz

MIT, siehe [LICENSE](LICENSE).
