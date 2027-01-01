"""python3 -m unittest: packet format and logic against a simulated headset."""
import asyncio
import contextlib
import io
import unittest
import barracuda as b


class FakeClient:
    def __init__(self):
        self.state, self.sent, self.headset = {b.BATTERY: 80, b.GAME: 0, b.EQ: 0}, [], None

    async def write_gatt_char(self, _, packet, response):
        self.sent.append(packet)
        if packet[0] & b.SET:
            self.state[packet[0] & 0x7F] = packet[3]
        else:
            self.headset.on_notify(None, bytes([0x55, 0, 1, 1]))  # unrelated notification
            self.headset.on_notify(None, bytes([packet[0], 1, 1, self.state[packet[0]]]))


def call(command, value=None):
    async def go():
        c = FakeClient()
        c.headset = b.Headset(c)
        return await b.run(c.headset, command, value), c
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        ok, c = asyncio.run(go())
    return ok, c, out.getvalue()


class Test(unittest.TestCase):
    def test_game_mode(self):
        ok, c, out = call("game", "on")
        self.assertTrue(ok)
        self.assertEqual(c.sent[0], bytes.fromhex("94000101"))
        self.assertEqual(out, "Game mode: on\n")

    def test_equalizer(self):
        ok, c, out = call("eq", "movie")
        self.assertEqual(c.sent[0], bytes.fromhex("93000109"))
        self.assertEqual(out, "Equalizer: movie\n")

    def test_info(self):
        self.assertEqual(call("info")[2], "Battery: 80%\nGame mode: off\nEqualizer: default\n")


if __name__ == "__main__":
    unittest.main()
