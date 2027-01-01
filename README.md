# barracuda-x-linux

Reads the battery and changes the game mode and equalizer of a Razer Barracuda X (2022) from Linux, over Bluetooth LE. The packet format comes from reading Razer's Android app.

![Packet format](docs/packets.png)

> [!IMPORTANT]
> The packets match the app's code, and the tests run against a simulated headset. This cleaned-up version has not been tried on a real headset yet. If you try it, please open an issue with the output of `-v`.

## Use

```sh
pip install -r requirements.txt

./barracuda.py                 # battery, game mode, equalizer
./barracuda.py game on         # low-latency mode
./barracuda.py eq movie        # default, game, music or movie
./barracuda.py -v battery      # also prints the raw packets
```

It finds the headset by its Razer service. Close the Razer app on your phone first. After a change it reads the setting back and tells you if the headset did not apply it.

## Protocol

| | |
|---|---|
| Service | `0000fd65-0000-1000-8000-00805f9b34fb` |
| Write | `416d0000-2d52-617a-6572-424c4501f40a` |
| Notify | `416d0001-2d52-617a-6572-424c4501f40a` |
| Read a setting | `[id, 00, 00]` |
| Write a setting | `[id + 80, 00, 01, value]` |

| Setting | ID | Values |
|---|---|---|
| Equalizer | `13` | `00` default, `07` game, `08` music, `09` movie |
| Game mode | `14` | `00` off, `01` on |
| Battery | `21` | percent, read only |

All numbers are hexadecimal. The value is the fourth byte of the reply.

The newer Barracuda X with Chroma uses another protocol and is not supported.

More detail: [blog post](https://safa.re/posts/razer-barracuda-x-linux/).

## AI disclosure

Most of this project, including the analysis, was done with help from AI (Claude).

MIT licence. Not affiliated with Razer.
