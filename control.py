"""Small CLI to control a Hisense ConnectLife air conditioner from the PC.

Run: venv/Scripts/python.exe control.py <device_name> [options]

Examples:
  venv/Scripts/python.exe control.py "Living room" --on
  venv/Scripts/python.exe control.py "Office" --off
  venv/Scripts/python.exe control.py "Office" --temp 24
  venv/Scripts/python.exe control.py "Office" --fan 3
"""

import argparse
import asyncio
import os

from dotenv import load_dotenv

from connectlife.api import ConnectLifeApi

load_dotenv()


async def main() -> None:
    parser = argparse.ArgumentParser(description="Control aircond ConnectLife")
    parser.add_argument("device", help="Nama device (nickname dalam app, contoh 'Office')")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--on", action="store_true", help="Hidupkan aircond")
    group.add_argument("--off", action="store_true", help="Matikan aircond")
    parser.add_argument("--temp", type=int, help="Set target suhu (°C)")
    parser.add_argument("--fan", type=int, choices=range(0, 6), help="Set kelajuan kipas (0=auto, 1-5)")
    args = parser.parse_args()

    email = os.environ["CONNECTLIFE_EMAIL"]
    password = os.environ["CONNECTLIFE_PASSWORD"]

    api = ConnectLifeApi(email, password)
    await api.login()
    appliances = await api.get_appliances()

    target = next(
        (a for a in appliances if a.device_nickname.lower() == args.device.lower()),
        None,
    )
    if target is None:
        names = ", ".join(a.device_nickname for a in appliances)
        print(f"Device '{args.device}' not found. Available devices: {names}")
        return

    properties: dict[str, str] = {}
    if args.on:
        properties["t_power"] = "1"
    if args.off:
        properties["t_power"] = "0"
    if args.temp is not None:
        properties["t_temp"] = str(args.temp)
    if args.fan is not None:
        properties["t_fan_speed"] = str(args.fan)

    if not properties:
        print("Takde option diberi. Status sekarang:")
        for key, value in sorted(target.status_list.items()):
            print(f"  {key} = {value}")
        return

    print(f"Set {target.device_nickname}: {properties}")
    await api.update_appliance(target.puid, properties)
    print("Command sent.")


if __name__ == "__main__":
    asyncio.run(main())
