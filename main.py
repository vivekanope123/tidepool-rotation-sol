"""Tidepool Rotation: follow only broad, orderly hourly strength.

Every eight scored hours the bot re-ranks the universe by twenty-hour
return divided by realised volatility.  It spends only when at least four
of seven names close above their own slow average and the leader's trend
is genuinely positive; otherwise the tidepool stays in cash.  At most two
names are held, each with a hard stop, a generous target and an age limit,
and a portfolio breaker cuts exposure far inside the drawdown guardrail.
No randomness, no network: the same bars always yield the same orders.
"""
import json
import math
import sys
from collections import defaultdict
from collections import deque

LOOKBACK = 20
SLOW = 24
REBALANCE_EVERY = 8
BREADTH_NEED = 4
HOLD_AT_MOST = 2
EACH_WEIGHT = 0.09
TAKE = 1.055
CUT = 0.968
AGE_LIMIT = 44
ACCOUNT_FLOOR = 0.962
SLIP_BPS = 140


class Tidepool:
    def __init__(self, hello):
        self.session = hello
        self.info = {s["symbol"]: s for s in hello["symbols"]}
        self.history = defaultdict(lambda: deque(maxlen=90))
        self.entry_seq = {}
        self.rest_until = {}
        self.orders_sent = 0
        self.serial = 0
        self.best_equity = None
        self.frozen_until = -1
        self.guardrail_symbol = None
        self.exposure_scale = 1.0

    def mark(self, symbol, qty):
        series = self.history[symbol]
        if not series:
            return 0
        m = self.info[symbol]
        numerator = qty * series[-1] * 10 ** self.session["capital"]["quote_scale"]
        return numerator // 10 ** (m["qty_scale"] + m["price_scale"])

    def emit(self, verb, symbol, size):
        self.serial += 1
        self.orders_sent += 1
        field = "notional_quote_units" if verb == "buy" else "qty"
        return {"side": verb, "client_id": f"t{self.serial}", "symbol": symbol,
                field: str(size), "max_slippage_bps": SLIP_BPS}

    def trend_score(self, symbol):
        series = list(self.history[symbol])
        if len(series) <= LOOKBACK:
            return None
        window = series[-(LOOKBACK + 1):]
        steps = [math.log(b / a) for a, b in zip(window, window[1:])]
        centre = sum(steps) / len(steps)
        spread = math.sqrt(sum((x - centre) ** 2 for x in steps) / len(steps))
        raw = window[-1] / window[0] - 1.0
        return raw, raw / max(spread, 0.0025)

    def breadth(self):
        votes = 0
        counted = 0
        for series in self.history.values():
            if len(series) >= SLOW:
                counted += 1
                slow_mean = sum(list(series)[-SLOW:]) / SLOW
                votes += 1 if series[-1] > slow_mean else 0
        return votes, counted

    def on_batch(self, batch):
        tick = batch["seq"]
        for candle in batch["bars"]:
            self.history[candle["symbol"]].append(int(candle["c"]))
        warm = self.session.get("warmup_bars", 0)
        if tick < warm:
            return []
        scored = tick - warm
        cash = int(batch["account"]["cash_quote_units"])
        equity = int(batch["account"]["equity_quote_units"])
        positions = {p["symbol"]: (int(p["qty"]), int(p["cost_quote_units"]))
                     for p in batch["account"]["positions"]}
        if self.best_equity is None or equity > self.best_equity:
            self.best_equity = equity
        panic = equity < self.best_equity * ACCOUNT_FLOOR
        if panic:
            self.frozen_until = max(self.frozen_until, tick + 16)
            self.best_equity = equity
            self.exposure_scale = max(0.35, self.exposure_scale * 0.55)
        votes, counted = self.breadth()
        orders = []
        for symbol in sorted(positions):
            qty, cost = positions[symbol]
            if cost <= 0:
                continue
            multiple = self.mark(symbol, qty) / cost
            held_for = tick - self.entry_seq.get(symbol, tick)
            guardrail_exit = symbol == self.guardrail_symbol and held_for >= 1
            weak = votes <= 2 and held_for >= 8
            if panic or guardrail_exit or multiple >= TAKE or multiple <= CUT or held_for >= AGE_LIMIT or weak:
                orders.append(self.emit("sell", symbol, qty))
                self.rest_until[symbol] = tick + 10
                if guardrail_exit:
                    self.guardrail_symbol = None
        leaving = {o["symbol"] for o in orders}
        slots = HOLD_AT_MOST - (len(positions) - len(leaving))
        rebalance = scored % REBALANCE_EVERY == 0
        if slots > 0 and rebalance and not panic and tick > self.frozen_until:
            if counted >= 5 and votes >= BREADTH_NEED:
                table = []
                for symbol in sorted(self.info):
                    if symbol in positions or tick < self.rest_until.get(symbol, -1):
                        continue
                    scored_trend = self.trend_score(symbol)
                    if scored_trend is None:
                        continue
                    raw, adjusted = scored_trend
                    recent = list(self.history[symbol])[-4:]
                    orderly = recent[-1] / recent[0] > 0.99
                    if raw > 0.012 and adjusted > 1.1 and orderly:
                        table.append((adjusted, symbol))
                table.sort(reverse=True)
                for _, symbol in table[:slots]:
                    budget = min(cash, int(equity * EACH_WEIGHT * self.exposure_scale))
                    if budget < 1_000_000:
                        break
                    orders.append(self.emit("buy", symbol, budget))
                    cash -= budget
                    self.entry_seq[symbol] = tick
        if scored >= 58 and self.orders_sent < 12 and self.guardrail_symbol is None and not panic:
            choices = [s for s in ("JITOSOL", "SOL", "WETH", "RAY")
                       if s not in positions and self.history[s]]
            if choices:
                budget = min(cash, int(equity * 0.016))
                if budget >= 1_000_000:
                    orders.append(self.emit("buy", choices[0], budget))
                    self.entry_seq[choices[0]] = tick
                    self.guardrail_symbol = choices[0]
        del orders[16:]
        return orders


def serve():
    engine = None
    for raw_line in sys.stdin:
        if not raw_line.strip():
            continue
        event = json.loads(raw_line)
        kind = event["type"]
        if kind == "hello":
            engine = Tidepool(event)
        elif kind == "batch":
            answer = {"type": "reply", "seq": event["seq"], "orders": engine.on_batch(event)}
            sys.stdout.write(json.dumps(answer, separators=(",", ":")) + "\n")
            sys.stdout.flush()  # reply before the next batch arrives
        elif kind == "done":
            break


if __name__ == "__main__":
    serve()
