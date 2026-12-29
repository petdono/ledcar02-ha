# Contributing

Use the issue forms to report a problem or suggest a feature. Include firmware and Home Assistant versions when known. Omit Bluetooth addresses, credentials and personal details.

## Test a change

Start with a fresh Python 3.12 virtual environment outside Home Assistant and run the following commands from the repository root.

```sh
python -m pip install bleak==3.1.0 voluptuous==0.16.0
python tests/check.py
```

These dependencies are for the test environment only. Home Assistant supplies its own Bluetooth dependencies at runtime.

Add regression tests for changed commands. Keep both output selectors covered and preserve the original LED 1 registry ID. For hardware checks, record the integration version, connection type, commands and visible results. Distinguish simulations from physical testing.

To test strand isolation, set LED 1 to red and LED 2 to blue. Dim LED 2, switch it off, wait at least 45 seconds and switch it back on. Confirm that LED 1 stays red and LED 2 returns at the previous brightness. Check an effect and the speed slider separately for each output.

## Pull requests

Describe the user-visible change and list the checks you ran. Credit third-party sources and include any required notices. Only contribute changes you can share under the project's MIT license. Keep publication and catalog submission separate from routine code changes.
