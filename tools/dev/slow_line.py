"""A bad line for network tests: passes UDP packets on between the guests and the host, a moment late, in both directions.
   python slow_line.py <listen on> <host's port> <seconds one way> [stop after seconds] [climb]
   climb: every second it gets so many seconds worse, for half a minute, as when somebody is sending a film meanwhile."""
import asyncio, sys, time

listen, host_port, lag = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3])
stop = float(sys.argv[4]) if len(sys.argv) > 4 else 600.0
climb = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
began = time.monotonic()


def late():
    return lag + climb * min(max(time.monotonic() - began - 8.0, 0.0), 30.0)


class ToGuest(asyncio.DatagramProtocol):
    """What the host says to one guest."""
    def __init__(self, front, addr):
        self.front, self.addr = front, addr

    def datagram_received(self, data, _):
        asyncio.get_running_loop().call_later(late(), self.front.sendto, data, self.addr)

    def error_received(self, _):
        pass          # Windows tells us when somebody has hung up. Fine.


class Front(asyncio.DatagramProtocol):
    def __init__(self):
        self.lines = {}

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, addr):
        asyncio.ensure_future(self.on(data, addr))

    async def on(self, data, addr):
        loop = asyncio.get_running_loop()
        if addr not in self.lines:
            self.lines[addr] = loop.create_future()
            t, _ = await loop.create_datagram_endpoint(lambda: ToGuest(self.transport, addr), remote_addr=("127.0.0.1", host_port))
            self.lines[addr].set_result(t)
        t = await self.lines[addr]
        loop.call_later(late(), t.sendto, data)

    def error_received(self, _):
        pass


async def main():
    await asyncio.get_running_loop().create_datagram_endpoint(Front, local_addr=("127.0.0.1", listen))
    print("slow line: %d -> %d, %.0f ms each way" % (listen, host_port, lag * 1000), flush=True)
    await asyncio.sleep(stop)

asyncio.run(main())
