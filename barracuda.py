#!/usr/bin/env python3
"""Control a Razer Barracuda X (2022) from Linux over Bluetooth LE.

  barracuda.py                    battery, game mode and equalizer
  barracuda.py game [on|off]      low-latency mode
  barracuda.py eq [default|game|music|movie]
  barracuda.py battery

The headset is found by its Razer service. Use -a ADDRESS to pick one, and -v to
see the raw packets. Needs bleak: pip install bleak
"""
import argparse
import asyncio
import sys

SERVICE = "0000fd65-0000-1000-8000-00805f9b34fb"
WRITE = "416d0000-2d52-617a-6572-424c4501f40a"
NOTIFY = "416d0001-2d52-617a-6572-424c4501f40a"

EQ, GAME, BATTERY = 0x13, 0x14, 0x21
SET = 0x80  # a setting is written with the top bit of its number set
PRESETS = {"default": 0, "game": 7, "music": 8, "movie": 9}


def read_packet(feature):
    return bytes([feature, 0, 0])


def write_packet(feature, value):
    return bytes([feature | SET, 0, 1, value])  # feature, 0, length, value


class Headset:
    def __init__(self, client, verbose=False):
        self.client, self.verbose = client, verbose
        self.replies = asyncio.Queue()

    def on_notify(self, _, data):
        if self.verbose:
            print("<", bytes(data).hex(" "), file=sys.stderr)
        self.replies.put_nowait(bytes(data))

    async def send(self, packet):
        if self.verbose:
            print(">", packet.hex(" "), file=sys.stderr)
        await self.client.write_gatt_char(WRITE, packet, response=False)

    async def get(self, feature):
        """Value of a setting, or None if the headset does not answer."""
        while not self.replies.empty():
            self.replies.get_nowait()
        await self.send(read_packet(feature))
        try:
            async with asyncio.timeout(3):
                while True:  # skip notifications about other settings
                    r = await self.replies.get()
                    if len(r) >= 4 and r[0] == feature:
                        return r[3]
        except TimeoutError:
            return None

    async def set(self, feature, value):
        """Write a setting, then read it back. True if it was applied."""
        await self.send(write_packet(feature, value))
        await asyncio.sleep(0.5)
        return await self.get(feature) == value


def show(name, value):
    if value is None:
        text = "no answer"
    elif name == "Battery":
        text = f"{value}%"
    elif name == "Game mode":
        text = "on" if value else "off"
    else:
        text = next((k for k, v in PRESETS.items() if v == value), f"preset {value}")
    print(f"{name}: {text}")
    return value is not None


async def run(headset, command, value):
    if command == "battery":
        return show("Battery", await headset.get(BATTERY))
    if command in ("game", "eq"):
        feature, name = (GAME, "Game mode") if command == "game" else (EQ, "Equalizer")
        if value is not None:
            number = {"on": 1, "off": 0}[value] if command == "game" else PRESETS[value]
            if not await headset.set(feature, number):
                print("The headset did not confirm the change.")
                return False
        return show(name, await headset.get(feature))
    ok = show("Battery", await headset.get(BATTERY))
    ok &= show("Game mode", await headset.get(GAME))
    return show("Equalizer", await headset.get(EQ)) and ok


async def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", default="info", choices=["info", "battery", "game", "eq"])
    ap.add_argument("value", nargs="?")
    ap.add_argument("-a", "--address")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args()
    allowed = {"game": ["on", "off"], "eq": list(PRESETS)}.get(a.command, [])
    if a.value is not None and a.value not in allowed:
        ap.error(f"{a.command} takes: {', '.join(allowed) or 'no value'}")

    from bleak import BleakClient, BleakScanner
    if a.address:
        device = await BleakScanner.find_device_by_address(a.address, timeout=10)
    else:
        device = await BleakScanner.find_device_by_filter(
            lambda d, adv: SERVICE in [u.lower() for u in adv.service_uuids], timeout=10)
    if not device:
        sys.exit("Headset not found. Turn it on, and close the Razer app on your phone.")
    async with BleakClient(device) as client:
        headset = Headset(client, a.verbose)
        await client.start_notify(NOTIFY, headset.on_notify)
        if not await run(headset, a.command, a.value):
            sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
