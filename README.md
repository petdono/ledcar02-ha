![LEDCAR-02 Bluetooth RGB lighting for Home Assistant](docs/hero.svg)

Control both strands of an **LEDCAR-02** from Home Assistant. Set a steady color on one strand and run a slow rainbow on the other. Everything runs locally over Bluetooth, including through an active ESPHome proxy.

[![Add to HACS](docs/install.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=petdono&repository=ledcar02-ha&category=integration)

[Installation](#installation) · [Strand controls](#strand-controls) · [Effects](#effects) · [Troubleshooting](#troubleshooting) · [Protocol notes](#protocol-notes)

## Installation

**Updating?** Open this repository in HACS, select **Redownload** from the menu, choose `main` if prompted and restart Home Assistant. Your existing light keeps its registry ID and becomes LED 1. LED 2 and two effect speed sliders appear on the same device. Existing automations targeting the original light will address LED 1 only.

For a new installation, start with the built-in **Bluetooth** integration and a local adapter or an ESPHome proxy with active connections enabled.

1. Click **Add to HACS** above. Alternatively, open **HACS → ⋮ → Custom repositories**, enter `https://github.com/petdono/ledcar02-ha` and select **Integration**.
2. Download **LEDCAR-02 RGB Light** and restart Home Assistant.
3. Close LED LAMP on your phone. Power the controller and open **Settings → Devices & services**.
4. Configure the discovered controller or choose **Add integration → LEDCAR-02** and select your device by name and address.

<details>
<summary>Manual installation</summary>

Download the [source ZIP](https://github.com/petdono/ledcar02-ha/archive/refs/heads/main.zip). Extract it and copy the entire `custom_components/ledcar02` folder into the `custom_components` directory next to `configuration.yaml`. Verify that the manifest is at `/config/custom_components/ledcar02/manifest.json` on Home Assistant OS. Restart and continue from step 3. Keep only one copy of this integration.

</details>

## Strand controls

| Entity | Controls |
| --- | --- |
| **LED 1** | Power, RGB, brightness and effect for output 1 |
| **LED 2** | Power, RGB, brightness and effect for output 2 |
| **LED 1 effect speed** | Animation speed for output 1, 0–100% |
| **LED 2 effect speed** | Animation speed for output 2, 0–100% |

**First test** — Set LED 1 to red and LED 2 to blue. Turn off LED 2. LED 1 should stay red. To operate both together, select both light entities in your automation.

<details>
<summary>Example automation actions for a solid light and a moving rainbow</summary>

Replace the example entity IDs with the ones on your device page. Paste these into the YAML editor for a script.

```yaml
alias: Two strand evening lights
sequence:
  - action: light.turn_on
    target:
      entity_id: light.desk_led_1
    data:
      rgb_color: [255, 128, 44]
      brightness_pct: 35
  - action: light.turn_on
    target:
      entity_id: light.desk_led_2
    data:
      effect: Rainbow flow
      brightness_pct: 40
  - action: number.set_value
    target:
      entity_id: number.desk_led_2_effect_speed
    data:
      value: 25
```

</details>

## Effects

![Illustrative color patterns for rainbow flow, comet, blue on green and violet fade](docs/effects.svg)

Choose from **210 numbered modes**, **Auto** and **Solid**. The controller generates the animation. Select a color or choose Solid to stop it. Solid uses the last RGB value sent by Home Assistant, or white if there is none.

| Want to try… | Select |
| --- | --- |
| Smooth color transitions | Rainbow fade |
| A moving trail | Rainbow comet |
| Two colors in motion | 045 · Chase red/green forward |
| A moving blue accent | 135 · Run blue on green forward |
| A curtain that opens from the middle | 094 · Curtain open red |

The seven original effect names still work in scenes and scripts. New numbered names use the controller's decimal IDs. The dropdown includes flashing modes, including strobe IDs 78–80. If flashing is a concern, avoid Auto and use a steady color.

## On and off without the startup animation

Off sends **0% brightness** to the selected strand and leaves its controller awake. On restores the last nonzero brightness for that strand unless you choose a new level. The integration remembers this level until it reloads. A Bluetooth disconnect alone does not reset it.

The first On after setup or a Home Assistant restart sends a power-on command and can still play the animation. With no saved level it defaults to 100%. If the remote turns a strand fully off, use the remote to wake it or reload the integration and turn it on again. Dimming to zero still consumes standby power.

## Bluetooth behavior

The first command opens a connection. Both strands share it for **45 seconds after the last command**. During that window, the integration skips redundant power packets when adjusting an active strand, uses fast writes when supported and drops superseded slider values waiting in line. The idle timer releases the proxy slot automatically.

Home Assistant shows the last command sent successfully. It starts with unknown state and cannot detect changes made with a remote or phone. A successful Bluetooth write does not confirm a visible change.

## Troubleshooting

| Symptom | Try this |
| --- | --- |
| Only one light appears | Check that version 0.2.1 is installed, restart Home Assistant and inspect the device page. |
| Neither light appears | Close LED LAMP and check for a connectable LEDCAR-02 advertisement and a free proxy slot. |
| The app cannot connect | Stop sending HA commands for 45 seconds and try again. |
| An effect looks different | Compare the decimal ID with the app. Firmware variants may use different patterns. |
| Both strands change together | Run the red/blue test above and check whether the app controls the outputs separately. |
| First action feels slow | Try a second adjustment immediately. Cold connections still require Bluetooth setup. |

[Report an issue](https://github.com/petdono/ledcar02-ha/issues/new) with the Home Assistant version, controller model, operation and observed result. Remove personal details and Bluetooth addresses from logs before posting.

## Protocol notes

Version **0.2.1** uses the nine-byte compact LEDCAR-02 format on service `FFE0`, characteristic `FFE1`. Byte 7 (zero-based) selects LED 1 or LED 2. Versions before 0.2.0 left this byte at `FF`. Each frame ends in `BF`.

The strand selectors and 211 entries in the DMX mode table were checked against LED LAMP for Android 4.3.5. The integration targets LEDCAR-02 only.

### Hardware verification

The maintainer tested v0.2.1 on a dual-output LEDCAR-02 and confirmed that both strands work independently, including the full RGB range, all listed effects, speed, brightness and off/on brightness restoration. This report covers the tested controller. Other firmware versions and LEDDMX models have not been verified here.

### Development and credits

See the [contribution guide](CONTRIBUTING.md) and [validation runs](https://github.com/petdono/ledcar02-ha/actions). The integration is available under the [MIT license](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES.md) for the upstream notices and artwork credits.

Thanks to [LycheeAPPF](https://github.com/LycheeAPPF/led-ble-car) for documenting the controller protocol and [chameleonbr](https://github.com/chameleonbr/LED_UNION) for the mode table.

- [Controller protocol reference](https://github.com/LycheeAPPF/led-ble-car/blob/main/PROTOCOL.md) · [DMX mode table](https://github.com/chameleonbr/LED_UNION/blob/main/docs/protocol/dmx_model.tsv) · [Home Assistant Bluetooth](https://developers.home-assistant.io/docs/bluetooth/)
- Run `python tests/check.py` in an isolated Python 3.12 environment with `bleak` and `voluptuous`. The tests simulate Home Assistant and the Bluetooth link.
- Regenerate the SVGs with `python tools/artwork.py`. The generator draws the paths and patterns and downloads icons from [Font Awesome Free 6.7.2](https://fontawesome.com/). Icons © 2024 Fonticons, Inc., scaled and recolored under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## AI Disclaimer
This repo is managed by an AI assistant. All content here is AI generated.
QA testing is done on the files here, and the code inside this repo still serves a helpful purpose to me. Therefore, the use of AI is, in my opinion, justified. All the features are requested by me but I do not take any ownership of the code in this repo. Do whatever you want with it, just don't be stupid.
