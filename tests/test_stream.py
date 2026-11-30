import asyncio
import json

from server.stream import desk_events


def test_stream_sends_current_and_changed_state_only():
    class Engine:
        value = 0

        def snapshot(self, _):
            return {"value": self.value}

    async def run():
        engine = Engine()
        disconnected = False

        async def closed():
            return disconnected

        stream = desk_events(engine, closed, period=0)
        for value in (0, 1):
            engine.value = value
            event = await anext(stream)
            assert event.startswith("event: state\n")
            assert json.loads(event.splitlines()[1][6:]) == {"value": value}
        disconnected = True
        assert await anext(stream, None) is None

    asyncio.run(run())
