# EET SolMate (local) for Home Assistant

Reads an EET SolMate directly on your home network via its REST API, without the EET cloud and without a password.

## Installation via HACS

1. HACS > top-right menu > Custom repositories.
2. Add `https://github.com/matthiaskrt/ha-eet-solmate-local` with type "Integration".
3. Download "EET SolMate (local)" and restart Home Assistant.
4. Settings > Devices & services > Add integration > "EET SolMate (local)".

## Manual installation

1. Copy the folder `custom_components/solmate_local` to `/config/custom_components/solmate_local`.
2. Restart Home Assistant.
3. Settings > Devices & services > Add integration > "EET SolMate (local)".
4. Enter the IP address of the SolMate and leave the port at 5825.

Assign a fixed IP address in your router. `.local` names do not work in every installation.

## Entities

- Power: PV total, PV input 1 and 2, injection, battery flow, charging, discharging, grid charging
- Battery level, temperature, operating mode, data valid
- Energy counters (kWh) for the Energy dashboard: PV, injection, battery charged, battery discharged, grid charging

Battery flow is negative while charging and positive while discharging.
The API does not provide energy counters. The integration calculates them from the power values, starting at 0. Longer outages are not counted.
The MPP output current is available but disabled by default.

## Actions

`set_charging_wattage`, `clear_charging_wattage`, `set_charging_profile` and `clear_charging_profile` control charging from the grid. They change settings on the device. The maximum permitted value is not documented.

Unofficial project, not affiliated with EET.

## License

MIT, see [LICENSE](LICENSE).
