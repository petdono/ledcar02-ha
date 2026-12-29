# LEDCAR-02 for Home Assistant · 0.1.1
## AI Disclaimer
This repo is managed by an AI assistant. All content here is AI generated.
QA testing is done on the files here, and the code inside this repo still serves a helpful purpose to me. Therefore, the use of AI is, in my opinion, justified. All the features are requested by me but I do not take any ownership of the code in this repo. Do whatever you want with it, just don't be stupid.

Local custom integration for LEDCAR-02-xxxx and other controllers advertising LEDCAR-02 or LEDCAR-02-*. Adds one RGB light per controller. This is a community-style prototype, tested offline only. No cloud service or Generic Bluetooth integration needed.

## Install through HACS

[Add this repository to HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=petdono&repository=ledcar02-ha&category=integration)

Alternatively open HACS → ⋮ → Custom repositories. Paste https://github.com/petdono/ledcar02-ha and choose Integration. Add it, download LEDCAR-02 RGB Light and restart Home Assistant. Continue at step 3 below. If an earlier manual copy is installed, back it up outside custom_components before installing. Keep only one copy of the integration.

## Manual installation and setup

1. Extract the ZIP on your computer. Copy the entire ledcar02 directory from custom_components into the custom_components directory next to your Home Assistant configuration.yaml. Create custom_components if missing. Verify the path is /config/custom_components/ledcar02/manifest.json on HA OS. Avoid a nested custom_components/custom_components folder. README.md and tests stay outside Home Assistant.
2. Restart Home Assistant. Keep the controller powered, close LED LAMP on your phone, and disconnect any other Bluetooth client using this light. The built-in Bluetooth integration needs a local adapter or a reachable ESPHome proxy with active connections and a free slot.
3. In Settings → Devices & services, select Configure on the discovered LEDCAR-02-xxxx. Alternatively use Add integration → LEDCAR-02 to pick from recently seen connectable controllers. Verify the name and address before confirming. No commands are sent on setup.
4. Open the light. Start with Off, then On. Pick red at half brightness. Try green and blue, then Rainbow fade. Select Solid or a color to stop an effect. If the color has never been set, Solid defaults to white.

## Behavior and troubleshooting

- The entity tracks commands locally. It starts unknown at each restart and does not restore a previous output automatically. Remote controls and power loss can leave the displayed state stale. A successful Bluetooth write does not guarantee a visible response.
- The controller handles animations. The seven presets are candidate SPI mode IDs from related hardware. Actual names and output routing may differ. This version does not independently address LED 1 and LED 2. Brightness uses percent with mode byte 0. If power works but brightness or modes do not, record the exact behavior and the LED LAMP mode that works.
- Each command batch opens a connection and releases it. Allow a few seconds between changes. Avoid rapid slider movements while testing. A failed batch may have applied only some changes. Retry the desired color and brightness.
- Missing device? Check the Bluetooth advertisement monitor, power cycle the controller, check proxy range and active slots, and retry discovery. If the integration is missing, verify the folder, restart HA and refresh the browser.
- A missing writable FFE1 under FFE0 stops all writes. If this occurs, collect the service and characteristic list and Home Assistant logs under Settings → System → Logs. Do not guess other characteristics.
- To remove, delete the integration entry, remove only the ledcar02 folder and restart HA.

## Implementation notes

Original Python implementation based on the published command descriptions. Only power, RGB, dimming and effect selection are implemented. Bluetooth and its Bleak dependencies come from Home Assistant. No changes to your ESPHome configuration are required if the proxy already supports active connections.

- [Compact command format and candidate effect IDs](https://github.com/LycheeAPPF/led-ble-car/blob/main/PROTOCOL.md)
- [Controller family notes](https://github.com/chameleonbr/LED_UNION)
- [Home Assistant Bluetooth API](https://developers.home-assistant.io/docs/bluetooth/)

To run the offline checks, use a separate Python 3.12 environment with bleak and voluptuous installed. From the extracted folder run `python tests/check.py`. Tests substitute Home Assistant and Bluetooth hardware with in-process doubles. They cannot establish real installation or firmware compatibility.
