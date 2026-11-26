"""Test script: login ke ConnectLife cloud dan senaraikan semua device + status terkini.

Run: venv/Scripts/python.exe list_devices.py
Perlukan .env (salin dari .env.example) dengan CONNECTLIFE_EMAIL / CONNECTLIFE_PASSWORD.
"""

import asyncio
import os

from dotenv import load_dotenv

from connectlife.api import ConnectLifeApi

load_dotenv()


async def main() -> None:
    email = os.environ["CONNECTLIFE_EMAIL"]
    password = os.environ["CONNECTLIFE_PASSWORD"]

    api = ConnectLifeApi(email, password)
    await api.login()
    print("Login berjaya.\n")

    appliances = await api.get_appliances()
    print(f"Jumpa {len(appliances)} device:\n")
    for a in appliances:
        online = "ONLINE" if a.offline_state == 1 else "OFFLINE"
        print(f"- {a.device_nickname}  [{a.device_type.value}]  ({online})")
        print(f"    device_id: {a.device_id}")
        print(f"    puid:      {a.puid}")
        print("    status:")
        for key, value in sorted(a.status_list.items()):
            print(f"      {key} = {value}")
        print()


if __name__ == "__main__":
    asyncio.run(main())
