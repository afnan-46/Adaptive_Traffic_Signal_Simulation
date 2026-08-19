import tkinter as tk
from tkinter import ttk
from dataclasses import dataclass

YELLOW_SECONDS = 3
ALL_RED_SECONDS = 2
PED_WALK_SECONDS = 12
MIN_GREEN = 10
MAX_QUEUE = 20

@dataclass
class SignalState:
    phase: str = "NS_GREEN"
    remaining: int = MIN_GREEN
    ns_ped_wait: bool = False
    ew_ped_wait: bool = False

class AdaptiveTrafficController:
    def __init__(self):
        self.state = SignalState()
        self.counts = {"NS": 5, "EW": 5}
        self.arrival_rate = {"NS": 1, "EW": 1}
        self.total_passed = {"NS": 0, "EW": 0}
        self.total_arrived = {"NS": 0, "EW": 0}
        self.ped_served = {"NS": 0, "EW": 0}
        self.emergency = None
        self.force_pedestrian = None
        self.last_direction = "EW"
        self.status = "Controller ready. Traffic will keep arriving on red lights."

    def set_counts(self, ns, ew):
        self.counts["NS"] = max(0, min(MAX_QUEUE, int(ns)))
        self.counts["EW"] = max(0, min(MAX_QUEUE, int(ew)))
        self.status = "Vehicle sensor values updated."

    def set_arrival_rates(self, ns_rate, ew_rate):
        self.arrival_rate["NS"] = max(0, int(ns_rate))
        self.arrival_rate["EW"] = max(0, int(ew_rate))
        self.status = "Traffic arrival rates updated."

    def add_vehicles(self, direction, amount=5):
        amount = max(1, int(amount))
        old = self.counts[direction]
        self.counts[direction] = min(MAX_QUEUE, self.counts[direction] + amount)
        added = self.counts[direction] - old
        self.total_arrived[direction] += added
        self.status = f"{added} new vehicles added to {direction}."

    def shorten_current_green(self, reason):
        if self.state.phase.endswith("_GREEN"):
            self.state.remaining = min(self.state.remaining, 3)
            self.status = reason + " Current green will safely change in at most 3 seconds."
        elif self.state.phase.endswith("_YELLOW") or self.state.phase == "ALL_RED":
            self.status = reason + " Request will be handled at the next decision point."
        else:
            self.status = reason + " Request is queued."

    def request_pedestrian(self, crossing):
        if crossing == "NS":
            self.state.ns_ped_wait = True
        else:
            self.state.ew_ped_wait = True
        self.force_pedestrian = crossing
        self.shorten_current_green(f"{crossing} pedestrian request accepted.")

    def request_emergency(self, direction):
        self.emergency = direction
        self.shorten_current_green(f"Emergency request for {direction} accepted.")

    def priority(self, direction):
        ped = self.state.ns_ped_wait if direction == "NS" else self.state.ew_ped_wait
        return 2 * self.counts[direction] + (5 if ped else 0)

    def green_duration(self, direction):
        n = self.counts[direction]
        if n <= 2:
            return 10
        if n <= 7:
            return 20
        return 30

    def choose_direction(self):
        if self.emergency:
            chosen = self.emergency
            self.emergency = None
            return chosen
        if self.force_pedestrian:
            chosen = self.force_pedestrian
            self.force_pedestrian = None
            return chosen
        ns_score, ew_score = self.priority("NS"), self.priority("EW")
        if ns_score == ew_score:
            return "EW" if self.last_direction == "NS" else "NS"
        return "NS" if ns_score > ew_score else "EW"

    def start_green(self, direction):
        self.last_direction = direction
        self.state.phase = f"{direction}_GREEN"
        self.state.remaining = self.green_duration(direction)
        self.status = f"{direction} traffic has green for {self.state.remaining} seconds."

    def advance_phase(self):
        p = self.state.phase
        if p == "NS_GREEN":
            self.state.phase, self.state.remaining = "NS_YELLOW", YELLOW_SECONDS
            self.status = "NS yellow: prepare to stop."
        elif p == "EW_GREEN":
            self.state.phase, self.state.remaining = "EW_YELLOW", YELLOW_SECONDS
            self.status = "EW yellow: prepare to stop."
        elif p.endswith("YELLOW"):
            self.state.phase, self.state.remaining = "ALL_RED", ALL_RED_SECONDS
            self.status = "All red: intersection is clearing."
        elif p == "ALL_RED":
            chosen = self.choose_direction()
            ped_wait = self.state.ns_ped_wait if chosen == "NS" else self.state.ew_ped_wait
            if ped_wait:
                self.state.phase = f"PED_{chosen}_WALK"
                self.state.remaining = PED_WALK_SECONDS
                self.status = f"{chosen} pedestrian WALK phase started."
            else:
                self.start_green(chosen)
        elif p == "PED_NS_WALK":
            self.state.ns_ped_wait = False
            self.ped_served["NS"] += 1
            self.start_green("EW")
        elif p == "PED_EW_WALK":
            self.state.ew_ped_wait = False
            self.ped_served["EW"] += 1
            self.start_green("NS")

    def add_arrivals(self):
        """Cars arrive only while their direction is red or during a pedestrian/all-red phase."""
        p = self.state.phase
        for direction in ("NS", "EW"):
            has_green = p == f"{direction}_GREEN"
            if not has_green and self.counts[direction] < MAX_QUEUE:
                added = min(self.arrival_rate[direction], MAX_QUEUE - self.counts[direction])
                self.counts[direction] += added
                self.total_arrived[direction] += added

    def tick(self):
        self.add_arrivals()
        p = self.state.phase
        if p == "NS_GREEN":
            passed = min(self.counts["NS"], 1)
            self.counts["NS"] -= passed
            self.total_passed["NS"] += passed
        elif p == "EW_GREEN":
            passed = min(self.counts["EW"], 1)
            self.counts["EW"] -= passed
            self.total_passed["EW"] += passed
        self.state.remaining -= 1
        if self.state.remaining <= 0:
            self.advance_phase()

class TrafficApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Adaptive Traffic Control System - Continuous Traffic")
        self.geometry("1100x730")
        self.resizable(False, False)
        self.controller = AdaptiveTrafficController()
        self.running = False
        self.after_id = None
        self.ns_var = tk.IntVar(value=5)
        self.ew_var = tk.IntVar(value=5)
        self.ns_rate_var = tk.IntVar(value=1)
        self.ew_rate_var = tk.IntVar(value=1)
        self.build_ui()
        self.refresh()

    def build_ui(self):
        left = ttk.Frame(self, padding=12)
        left.pack(side="left", fill="y")
        ttk.Label(left, text="Adaptive Traffic Controller", font=("Arial", 16, "bold")).pack(pady=(0, 10))
        ttk.Label(left, text="Current queue sensors", font=("Arial", 11, "bold")).pack(anchor="w")
        self.make_spinbox(left, "North–South vehicle count", self.ns_var, 0, MAX_QUEUE)
        self.make_spinbox(left, "East–West vehicle count", self.ew_var, 0, MAX_QUEUE)
        ttk.Button(left, text="Set current vehicle counts", command=self.update_counts).pack(fill="x", pady=4)
        ttk.Label(left, text="Traffic arriving each red-light second", font=("Arial", 11, "bold")).pack(anchor="w", pady=(7, 0))
        self.make_spinbox(left, "NS arrival rate", self.ns_rate_var, 0, 3)
        self.make_spinbox(left, "EW arrival rate", self.ew_rate_var, 0, 3)
        ttk.Button(left, text="Update arrival rates", command=self.update_rates).pack(fill="x", pady=4)
        row = ttk.Frame(left)
        row.pack(fill="x", pady=2)
        ttk.Button(row, text="+5 NS cars", command=lambda: self.add_cars("NS")).pack(side="left", expand=True, fill="x", padx=(0, 2))
        ttk.Button(row, text="+5 EW cars", command=lambda: self.add_cars("EW")).pack(side="left", expand=True, fill="x", padx=(2, 0))
        ttk.Separator(left).pack(fill="x", pady=7)
        ttk.Label(left, text="Pedestrian requests", font=("Arial", 11, "bold")).pack(anchor="w")
        ttk.Button(left, text="Request NS crossing", command=lambda: self.ped_request("NS")).pack(fill="x", pady=2)
        ttk.Button(left, text="Request EW crossing", command=lambda: self.ped_request("EW")).pack(fill="x", pady=2)
        ttk.Separator(left).pack(fill="x", pady=7)
        ttk.Label(left, text="Priority requests", font=("Arial", 11, "bold")).pack(anchor="w")
        ttk.Button(left, text="Emergency: NS", command=lambda: self.emergency("NS")).pack(fill="x", pady=2)
        ttk.Button(left, text="Emergency: EW", command=lambda: self.emergency("EW")).pack(fill="x", pady=2)
        ttk.Button(left, text="Start simulation", command=self.start).pack(fill="x", pady=(10, 2))
        ttk.Button(left, text="Pause simulation", command=self.pause).pack(fill="x", pady=2)
        ttk.Button(left, text="Reset", command=self.reset).pack(fill="x", pady=2)
        self.info = ttk.Label(left, text="", justify="left", wraplength=325)
        self.info.pack(anchor="w", pady=10)
        self.canvas = tk.Canvas(self, width=720, height=690, bg="#9ccbf5", highlightthickness=0)
        self.canvas.pack(side="right", padx=12, pady=12)

    def make_spinbox(self, parent, text, variable, minimum, maximum):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text=text).pack(anchor="w")
        tk.Spinbox(row, from_=minimum, to=maximum, textvariable=variable, width=8).pack(anchor="w")

    def update_counts(self):
        self.controller.set_counts(self.ns_var.get(), self.ew_var.get())
        self.refresh()

    def update_rates(self):
        self.controller.set_arrival_rates(self.ns_rate_var.get(), self.ew_rate_var.get())
        self.refresh()

    def add_cars(self, direction):
        self.controller.add_vehicles(direction, 5)
        if direction == "NS":
            self.ns_var.set(self.controller.counts["NS"])
        else:
            self.ew_var.set(self.controller.counts["EW"])
        self.refresh()

    def ped_request(self, crossing):
        self.controller.request_pedestrian(crossing)
        self.refresh()

    def emergency(self, direction):
        self.controller.request_emergency(direction)
        self.refresh()

    def start(self):
        self.update_counts()
        self.update_rates()
        if not self.running:
            self.running = True
            self.run_loop()

    def pause(self):
        self.running = False
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None
        self.controller.status = "Simulation paused. You can edit counts or arrival rates."
        self.refresh()

    def reset(self):
        self.pause()
        self.controller = AdaptiveTrafficController()
        self.ns_var.set(5)
        self.ew_var.set(5)
        self.ns_rate_var.set(1)
        self.ew_rate_var.set(1)
        self.refresh()

    def run_loop(self):
        if not self.running:
            return
        self.controller.tick()
        self.refresh()
        self.after_id = self.after(1000, self.run_loop)

    def lamp(self, x, y, color, active):
        self.canvas.create_oval(x, y, x + 23, y + 23, fill=color if active else "#3d3d3d", outline="white")

    def draw_car(self, x, y, horizontal, color):
        if horizontal:
            self.canvas.create_rectangle(x, y, x + 30, y + 15, fill=color, outline="black")
        else:
            self.canvas.create_rectangle(x, y, x + 15, y + 30, fill=color, outline="black")

    def refresh(self):
        c, s = self.controller, self.controller.state
        p = s.phase
        self.ns_var.set(c.counts["NS"])
        self.ew_var.set(c.counts["EW"])
        self.canvas.delete("all")
        self.canvas.create_rectangle(0, 275, 720, 445, fill="#4c535c", outline="")
        self.canvas.create_rectangle(275, 0, 445, 690, fill="#4c535c", outline="")
        self.canvas.create_rectangle(275, 275, 445, 445, fill="#31363b", outline="")
        for x in range(0, 720, 30):
            self.canvas.create_rectangle(x, 355, x + 16, 361, fill="white", outline="")
        for y in range(0, 690, 30):
            self.canvas.create_rectangle(356, y, 362, y + 16, fill="white", outline="")
        for x, y, text in [(360, 30, "NORTH"), (360, 660, "SOUTH"), (50, 370, "WEST"), (670, 370, "EAST")]:
            self.canvas.create_text(x, y, text=text, fill="black", font=("Arial", 12, "bold"))
        ns_green, ns_yellow = p == "NS_GREEN", p == "NS_YELLOW"
        ew_green, ew_yellow = p == "EW_GREEN", p == "EW_YELLOW"
        self.lamp(250, 245, "#29c45a", ns_green); self.lamp(250, 272, "#ffd21f", ns_yellow); self.lamp(250, 299, "#e63b3b", not ns_green and not ns_yellow)
        self.lamp(447, 447, "#29c45a", ew_green); self.lamp(447, 474, "#ffd21f", ew_yellow); self.lamp(447, 501, "#e63b3b", not ew_green and not ew_yellow)
        for i in range(min(c.counts["NS"], 10)):
            self.draw_car(300 + (i % 2) * 38, 100 + (i // 2) * 38, False, "#1976d2")
        for i in range(min(c.counts["EW"], 10)):
            self.draw_car(485 + (i // 2) * 38, 300 + (i % 2) * 25, True, "#f57c00")
        if c.counts["NS"] > 10:
            self.canvas.create_text(330, 85, text=f"+{c.counts['NS'] - 10} more", fill="white", font=("Arial", 10, "bold"))
        if c.counts["EW"] > 10:
            self.canvas.create_text(510, 280, text=f"+{c.counts['EW'] - 10} more", fill="white", font=("Arial", 10, "bold"))
        ped_ns, ped_ew = p == "PED_NS_WALK", p == "PED_EW_WALK"
        self.canvas.create_text(145, 470, text="NS pedestrian: WALK" if ped_ns else "NS pedestrian: STOP", fill="#087f23" if ped_ns else "#8b0000", font=("Arial", 11, "bold"))
        self.canvas.create_text(575, 240, text="EW pedestrian: WALK" if ped_ew else "EW pedestrian: STOP", fill="#087f23" if ped_ew else "#8b0000", font=("Arial", 11, "bold"))
        self.canvas.create_rectangle(235, 565, 485, 640, fill="white", outline="#222", width=2)
        self.canvas.create_text(360, 588, text=p.replace("_", " "), font=("Arial", 15, "bold"))
        self.canvas.create_text(360, 616, text=f"Time remaining: {s.remaining} s", font=("Arial", 12))
        self.info.config(text=(f"Status: {c.status}\n\n"
                               f"Current phase: {p}\nTime remaining: {s.remaining} s\n\n"
                               f"NS queue: {c.counts['NS']} | priority: {c.priority('NS')} | arrivals/red sec: {c.arrival_rate['NS']}\n"
                               f"EW queue: {c.counts['EW']} | priority: {c.priority('EW')} | arrivals/red sec: {c.arrival_rate['EW']}\n\n"
                               f"Pedestrian pending — NS: {s.ns_ped_wait}, EW: {s.ew_ped_wait}\n"
                               f"Emergency pending: {c.emergency or 'None'}\n"
                               f"Vehicles passed — NS: {c.total_passed['NS']}, EW: {c.total_passed['EW']}\n"
                               f"Vehicles arrived — NS: {c.total_arrived['NS']}, EW: {c.total_arrived['EW']}\n"
                               f"Pedestrians served — NS: {c.ped_served['NS']}, EW: {c.ped_served['EW']}"))

if __name__ == "__main__":
    TrafficApp().mainloop()
