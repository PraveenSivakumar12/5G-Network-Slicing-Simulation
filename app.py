import tkinter as tk
from tkinter import ttk, scrolledtext
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import random
import time
import threading
from collections import deque

class NetworkSlice:
    def __init__(self, name, priority, min_bw, max_bw, target_latency):
        self.name = name
        self.priority = priority
        self.min_bw = min_bw
        self.max_bw = max_bw
        self.target_latency = target_latency
        self.current_usage = 0
        self.latency = target_latency
        self.throughput = 0
        self.packet_loss = 0
        self.is_active = False

class SlicingSimulation:
    def __init__(self):
        self.total_bandwidth = 500  # Mbps
        self.slices = {
            "Video": NetworkSlice("Video", 2, 50, 300, 50),     # High BW
            "IoT": NetworkSlice("IoT", 3, 5, 50, 150),          # Low Power/BW
            "Emergency": NetworkSlice("Emergency", 1, 10, 100, 5) # Low Latency, High Priority
        }
        self.running = False
        self.history = {name: {"latency": deque(maxlen=20), "throughput": deque(maxlen=20), 
                               "loss": deque(maxlen=20), "usage": deque(maxlen=20)} 
                        for name in self.slices.keys()}
        self.time_steps = deque(maxlen=20)
        self.step_counter = 0

    def start(self):
        self.running = True
        self.simulation_thread = threading.Thread(target=self.run_sim_loop, daemon=True)
        self.simulation_thread.start()

    def stop(self):
        self.running = False

    def run_sim_loop(self):
        while self.running:
            self.update_simulation()
            time.sleep(1)

    def update_simulation(self):
        allocated_bw = 0
        
        # Priority-based bandwidth allocation simulation
        sorted_slices = sorted(self.slices.values(), key=lambda x: x.priority)
        
        remaining_bw = self.total_bandwidth
        
        self.step_counter += 1
        self.time_steps.append(self.step_counter)

        for slice_obj in sorted_slices:
            if not slice_obj.is_active:
                slice_obj.current_usage = 0
                slice_obj.throughput = 0
                slice_obj.latency = slice_obj.target_latency
                slice_obj.packet_loss = 0
            else:
                # Simulate traffic demand
                demand = random.uniform(slice_obj.min_bw, slice_obj.max_bw)
                
                # Emergency slice gets what it wants first
                actual_bw = min(demand, remaining_bw)
                remaining_bw -= actual_bw
                
                slice_obj.current_usage = actual_bw
                slice_obj.throughput = actual_bw * random.uniform(0.9, 1.0)
                
                # Calculate latency based on congestion
                congestion = demand / (actual_bw + 0.1)
                slice_obj.latency = slice_obj.target_latency * congestion + random.uniform(0, 5)
                
                # Packet loss increases with congestion
                if congestion > 1.1:
                    slice_obj.packet_loss = min(100, (congestion - 1) * 20 + random.uniform(0, 5))
                else:
                    slice_obj.packet_loss = random.uniform(0, 0.5)
            
            # Update history
            self.history[slice_obj.name]["latency"].append(slice_obj.latency)
            self.history[slice_obj.name]["throughput"].append(slice_obj.throughput)
            self.history[slice_obj.name]["loss"].append(slice_obj.packet_loss)
            self.history[slice_obj.name]["usage"].append(slice_obj.current_usage)

class DashboardApp:
    def __init__(self, root):
        self.root = root
        self.root.title("5G Network Slicing Simulation Dashboard")
        self.root.geometry("1200x800")
        self.root.configure(bg="#1a1a1a")

        self.sim = SlicingSimulation()
        self.setup_ui()
        self.update_ui_loop()

    def setup_ui(self):
        # Style
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TFrame", background="#1a1a1a")
        style.configure("TLabel", background="#1a1a1a", foreground="#ffffff", font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=5)
        style.configure("Header.TLabel", font=("Segoe UI", 16, "bold"), foreground="#00e5ff")

        # Layout
        self.main_container = ttk.Frame(self.root)
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Left Panel (Controls)
        self.left_panel = ttk.Frame(self.main_container, width=250)
        self.left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        ttk.Label(self.left_panel, text="5G CONTROL PANEL", style="Header.TLabel").pack(pady=20)

        # Simulation Toggle
        self.start_btn = ttk.Button(self.left_panel, text="START SIMULATION", command=self.toggle_sim)
        self.start_btn.pack(fill=tk.X, pady=10)

        # Slice Selection & Traffic Generation
        ttk.Label(self.left_panel, text="SLICE CONFIGURATION", font=("Segoe UI", 12, "bold")).pack(pady=(20, 10))
        
        for name, slice_obj in self.sim.slices.items():
            frame = ttk.Frame(self.left_panel)
            frame.pack(fill=tk.X, pady=5)
            
            var = tk.BooleanVar(value=False)
            setattr(self, f"{name}_var", var)
            
            cb = tk.Checkbutton(frame, text=name, variable=var, bg="#1a1a1a", fg="#ffffff", 
                                selectcolor="#1a1a1a", activebackground="#1a1a1a", activeforeground="#00e5ff",
                                font=("Segoe UI", 10), command=lambda n=name: self.on_slice_toggle(n))
            cb.pack(side=tk.LEFT)
            
            status_dot = tk.Label(frame, text="●", fg="red", bg="#1a1a1a", font=("Segoe UI", 14))
            status_dot.pack(side=tk.RIGHT)
            setattr(self, f"{name}_dot", status_dot)

        # Status Display
        ttk.Label(self.left_panel, text="SIMULATION LOGS", font=("Segoe UI", 12, "bold")).pack(pady=(30, 10))
        self.log_area = scrolledtext.ScrolledText(self.left_panel, width=30, height=15, bg="#0d0d0d", fg="#00ff41", font=("Consolas", 9))
        self.log_area.pack(fill=tk.BOTH, expand=True)

        # Right Panel (Graphs)
        self.right_panel = ttk.Frame(self.main_container)
        self.right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Matplotlib Figures
        self.fig, self.axs = plt.subplots(2, 2, figsize=(10, 8), facecolor='#1a1a1a')
        self.fig.tight_layout(pad=4.0)
        
        self.titles = ["Latency (ms)", "Throughput (Mbps)", "Packet Loss (%)", "Bandwidth Usage (Mbps)"]
        self.metrics_keys = ["latency", "throughput", "loss", "usage"]
        self.colors = {"Video": "#ff007f", "IoT": "#00ff41", "Emergency": "#00e5ff"}

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.right_panel)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def toggle_sim(self):
        if not self.sim.running:
            self.sim.start()
            self.start_btn.config(text="STOP SIMULATION")
            self.log("Simulation started...")
        else:
            self.sim.stop()
            self.start_btn.config(text="START SIMULATION")
            self.log("Simulation stopped.")

    def on_slice_toggle(self, name):
        var = getattr(self, f"{name}_var")
        dot = getattr(self, f"{name}_dot")
        self.sim.slices[name].is_active = var.get()
        if var.get():
            dot.config(fg="#00ff41")
            self.log(f"Traffic generated for {name} slice.")
        else:
            dot.config(fg="red")
            self.log(f"Traffic stopped for {name} slice.")

    def log(self, message):
        timestamp = time.strftime("%H:%M:%S")
        self.log_area.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_area.see(tk.END)

    def update_ui_loop(self):
        if self.sim.running:
            self.plot_graphs()
        self.root.after(1000, self.update_ui_loop)

    def plot_graphs(self):
        for i, ax in enumerate(self.axs.flat):
            ax.clear()
            ax.set_facecolor('#0d0d0d')
            ax.set_title(self.titles[i], color='#ffffff', fontsize=10)
            ax.tick_params(colors='#ffffff', labelsize=8)
            for spine in ax.spines.values():
                spine.set_color('#444444')
            
            metric_key = self.metrics_keys[i]
            
            for slice_name in self.sim.slices.keys():
                if len(self.sim.history[slice_name][metric_key]) > 0:
                    ax.plot(self.sim.time_steps, self.sim.history[slice_name][metric_key], 
                            label=slice_name, color=self.colors[slice_name], linewidth=2)
            
            if i == 0: # Add legend to the first plot
                ax.legend(facecolor='#1a1a1a', labelcolor='#ffffff', fontsize=7, loc='upper left')

        self.canvas.draw()

if __name__ == "__main__":
    root = tk.Tk()
    app = DashboardApp(root)
    root.mainloop()
