# gui.py
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import matplotlib
matplotlib.use('TkAgg')
import threading
import os
import json  # For shape parsing
from rectpack import newPacker
from utils.database import init_db, get_connection
from utils.stock_manager import extract_offcuts_from_bin, save_offcut
from utils.visualizer import visualize_sheet

# Ensure output directory exists
os.makedirs("output", exist_ok=True)

class GlassOptimizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🏭 Glass Cutting Optimizer")
        self.root.geometry("1000x700")

        # Tabs
        self.tab_control = ttk.Notebook(root)
        self.tab_stock = ttk.Frame(self.tab_control)
        self.tab_add = ttk.Frame(self.tab_control)
        self.tab_orders = ttk.Frame(self.tab_control)
        self.tab_optimize = ttk.Frame(self.tab_control)

        self.tab_control.add(self.tab_stock, text='View Stock')
        self.tab_control.add(self.tab_add, text='Add Glass')
        self.tab_control.add(self.tab_orders, text='Build Order')
        self.tab_control.add(self.tab_optimize, text='Optimize')
        self.tab_control.pack(expand=1, fill="both")

        # Current order list: (label, width, height, qty, material)
        self.current_order_list = []

        # Initialize DB
        init_db()
        self.create_widgets()
        self.refresh_stock()

    def create_widgets(self):
        self.create_stock_tab()
        self.create_add_tab()
        self.create_order_tab()
        self.create_optimize_tab()

    def create_stock_tab(self):
        frame = ttk.LabelFrame(self.tab_stock, text="Current Stock", padding=10)
        frame.pack(padx=10, pady=10, fill="both", expand=True)

        self.stock_tree = ttk.Treeview(frame, columns=("ID", "Width", "Height", "Material", "Type"), show="headings", height=15)
        self.stock_tree.pack(fill="both", expand=True)

        for col in self.stock_tree["columns"]:
            self.stock_tree.heading(col, text=col)
            self.stock_tree.column(col, anchor="center", width=100)

        vscroll = ttk.Scrollbar(frame, orient="vertical", command=self.stock_tree.yview)
        self.stock_tree.configure(yscrollcommand=vscroll.set)
        vscroll.pack(side="right", fill="y")

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=10)

        ttk.Button(btn_frame, text="🔁 Refresh", command=self.refresh_stock).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="🗑️ Delete Selected", command=self.delete_stock).pack(side="left", padx=5)

        # Bind double-click to preview offcut
        self.stock_tree.bind("<Double-1>", self.on_stock_double_click)

    def create_add_tab(self):
        frame = ttk.LabelFrame(self.tab_add, text="Add Glass to Stock", padding=10)
        frame.pack(padx=10, pady=10, fill="both", expand=True)

        f = ttk.Frame(frame)
        f.pack(pady=20)

        ttk.Label(f, text="Width (mm):").grid(row=0, column=0, padx=10, pady=5)
        self.width_entry = ttk.Entry(f, width=12)
        self.width_entry.grid(row=0, column=1, padx=10, pady=5)
        self.width_entry.insert(0, "2000")

        ttk.Label(f, text="Height (mm):").grid(row=1, column=0, padx=10, pady=5)
        self.height_entry = ttk.Entry(f, width=12)
        self.height_entry.grid(row=1, column=1, padx=10, pady=5)
        self.height_entry.insert(0, "3000")

        ttk.Label(f, text="Material:").grid(row=2, column=0, padx=10, pady=5)
        self.material_entry = ttk.Entry(f, width=12)
        self.material_entry.grid(row=2, column=1, padx=10, pady=5)
        self.material_entry.insert(0, "tempered")

        ttk.Label(f, text="Quantity:").grid(row=3, column=0, padx=10, pady=5)
        self.qty_entry = ttk.Entry(f, width=12)
        self.qty_entry.grid(row=3, column=1, padx=10, pady=5)
        self.qty_entry.insert(0, "1")

        ttk.Button(frame, text="➕ Add to Stock", command=self.add_glass).pack(pady=10)

    def create_order_tab(self):
        frame = ttk.LabelFrame(self.tab_orders, text="Build Current Order", padding=10)
        frame.pack(padx=10, pady=10, fill="both", expand=True)

        f = ttk.Frame(frame)
        f.pack(pady=10)

        ttk.Label(f, text="Label:").grid(row=0, column=0, padx=5, pady=5)
        self.order_label = ttk.Entry(f, width=12)
        self.order_label.grid(row=0, column=1, padx=5, pady=5)
        self.order_label.insert(0, "Panel")

        ttk.Label(f, text="Width:").grid(row=0, column=2, padx=5, pady=5)
        self.order_width = ttk.Entry(f, width=8)
        self.order_width.grid(row=0, column=3, padx=5, pady=5)
        self.order_width.insert(0, "500")

        ttk.Label(f, text="Height:").grid(row=0, column=4, padx=5, pady=5)
        self.order_height = ttk.Entry(f, width=8)
        self.order_height.grid(row=0, column=5, padx=5, pady=5)
        self.order_height.insert(0, "500")

        ttk.Label(f, text="Qty:").grid(row=0, column=6, padx=5, pady=5)
        self.order_qty = ttk.Entry(f, width=5)
        self.order_qty.grid(row=0, column=7, padx=5, pady=5)
        self.order_qty.insert(0, "1")

        ttk.Label(f, text="Material:").grid(row=0, column=8, padx=5, pady=5)
        self.order_material = ttk.Entry(f, width=10)
        self.order_material.grid(row=0, column=9, padx=5, pady=5)
        self.order_material.insert(0, "tempered")

        ttk.Button(f, text="➕ Add to Order", command=self.add_to_order).grid(row=0, column=10, padx=10)

        # Order list
        self.order_listbox = tk.Listbox(frame, height=12, font=("Courier", 10))
        self.order_listbox.pack(fill="both", expand=True, pady=5)

        # Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=5)

        ttk.Button(btn_frame, text="🗑️ Remove Selected", command=self.remove_from_order).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="🧹 Clear All", command=self.clear_order).pack(side="left", padx=5)

    def create_optimize_tab(self):
        frame = ttk.Frame(self.tab_optimize)
        frame.pack(pady=50)

        ttk.Label(frame, text="Run optimization on current order", font=("Helvetica", 12)).pack()

        opt_btn = ttk.Button(frame, text="⚙️ Run Optimizer", command=self.run_optimize)
        opt_btn.pack(pady=10)

        viz_btn = ttk.Button(frame, text="🖼️ Show Layout", command=self.show_layout)
        viz_btn.pack(pady=5)

        png_btn = ttk.Button(frame, text="🖼️ Save as PNG", command=self.save_layout_as_png)
        png_btn.pack(pady=5)

        pdf_btn = ttk.Button(frame, text="📄 Save as PDF", command=self.save_layout_as_pdf)
        pdf_btn.pack(pady=5)

        self.log_text = scrolledtext.ScrolledText(frame, height=12, width=80)
        self.log_text.pack(pady=10)

    # === METHODS ===
    def refresh_stock(self):
        for item in self.stock_tree.get_children():
            self.stock_tree.delete(item)
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM stock ORDER BY width * height DESC")
        rows = cursor.fetchall()
        conn.close()
        for s in rows:
            self.stock_tree.insert("", "end", values=(s['id'], s['width'], s['height'], s['material'], s['type']))

    def add_glass(self):
        try:
            width = int(self.width_entry.get())
            height = int(self.height_entry.get())
            material = self.material_entry.get().strip()
            qty = int(self.qty_entry.get())
            if not material:
                messagebox.showerror("Error", "Material is required")
                return
            if qty <= 0:
                messagebox.showerror("Error", "Quantity must be > 0")
                return

            import random
            for _ in range(qty):
                stock_id = f"S{random.randint(1000, 9999)}"
                conn = get_connection()
                conn.execute(
                    "INSERT INTO stock (id, width, height, material, type, source) VALUES (?, ?, ?, ?, ?, ?)",
                    (stock_id, width, height, material, "full_sheet", "gui")
                )
                conn.commit()
                conn.close()

            self.refresh_stock()
            self.log(f"✅ Added {qty} × {width}x{height} {material}")
            messagebox.showinfo("Success", f"Added {qty} sheet(s)")
        except ValueError:
            messagebox.showerror("Error", "Numbers only for size/qty")

    def delete_stock(self):
        selected = self.stock_tree.selection()
        if not selected:
            messagebox.showwarning("Select", "Choose a row to delete")
            return
        item = self.stock_tree.item(selected[0])
        stock_id = item['values'][0]
        if messagebox.askyesno("Delete", f"Delete {stock_id}?"):
            conn = get_connection()
            conn.execute("DELETE FROM stock WHERE id = ?", (stock_id,))
            conn.commit()
            conn.close()
            self.refresh_stock()
            self.log(f"🗑️ Deleted {stock_id}")

    def add_to_order(self):
        try:
            label = self.order_label.get().strip() or "Unnamed"
            w = int(self.order_width.get())
            h = int(self.order_height.get())
            qty = int(self.order_qty.get())
            mat = self.order_material.get().strip()
            if not mat:
                messagebox.showerror("Error", "Material required")
                return
            if qty <= 0:
                messagebox.showerror("Error", "Qty > 0")
                return
            self.current_order_list.append((label, w, h, qty, mat))
            self.order_listbox.insert("end", f"{label}: {w}x{h} ×{qty} [{mat}]")
        except ValueError:
            messagebox.showerror("Error", "Size and Qty must be numbers")

    def remove_from_order(self):
        sel = self.order_listbox.curselection()
        if sel:
            idx = sel[0]
            self.order_listbox.delete(idx)
            self.current_order_list.pop(idx)

    def clear_order(self):
        self.order_listbox.delete(0, "end")
        self.current_order_list.clear()
        self.log("🧹 Order cleared")


    def run_optimize(self):
        if not self.current_order_list:
            messagebox.showwarning("Empty", "Add items to order first")
            return

        def target():
            try:
                # Flatten order
                from collections import defaultdict
                by_mat = defaultdict(list)
                for _, w, h, qty, mat in self.current_order_list:
                    for _ in range(qty):
                        by_mat[mat].append((w, h))

                packer = newPacker(rotation=True)
                used_stock_ids = []

                for material, pieces in by_mat.items():
                    conn = get_connection()
                    conn.row_factory = sqlite3.Row
                    stock_items = conn.execute(
                        "SELECT id, width, height, type FROM stock WHERE material = ? ORDER BY CASE WHEN type = 'offcut' THEN 0 WHEN type = 'custom' THEN 1 ELSE 2 END, width*height",
                        (material,)
                    ).fetchall()
                    # Log all available stock for this material
                    if stock_items:
                        self.log(f"Available stock for {material}:")
                        for s in stock_items:
                            self.log(f"  id={s['id']} type={s['type']} {s['width']}x{s['height']}")
                    conn.close()

                    if not stock_items:
                        self.log(f"⚠️ No stock for {material}")
                        continue

                    # Add bins and map to stock ID
                    for s in stock_items:
                        bin_idx = packer.add_bin(s['width'], s['height'])
                        if not hasattr(packer, 'bin_to_stock'):
                            packer.bin_to_stock = {}
                        packer.bin_to_stock[bin_idx] = s['id']  # ← Critical: map bin to stock ID

                    for w, h in pieces:
                        packer.add_rect(w, h)

                    packer.pack()

                    if len(packer) == 0:
                        self.log("❌ No solution found")
                        return

                    self.packer = packer
                    self.log(f"✅ Used {len(packer)} sheet(s)")

                    # --- REMOVE USED SHEETS ---
                    conn = get_connection()
                    try:
                        used_ids = set()
                        if hasattr(packer, 'bin_to_stock'):
                            self.log(f"packer.bin_to_stock mapping: {packer.bin_to_stock}")
                            for bin_idx in range(len(packer)):
                                if bin_idx in packer.bin_to_stock:
                                    stock_id = packer.bin_to_stock[bin_idx]
                                    self.log(f"bin_idx={bin_idx}, stock_id={stock_id} ({type(stock_id)})")
                                    used_ids.add(stock_id)
                                    # Log which stock was used (offcut/full sheet)
                                    conn2 = get_connection()
                                    row = conn2.execute("SELECT id, type, width, height FROM stock WHERE id = ?", (stock_id,)).fetchone()
                                    if row:
                                        self.log(f"Used stock id {row['id']} ({row['type']}, {row['width']}x{row['height']}) for bin {bin_idx+1}")
                                    else:
                                        self.log(f"WARNING: stock_id {stock_id} not found in DB!")
                                    conn2.close()

                        self.log(f"used_ids before deletion: {used_ids}")
                        if used_ids:
                            placeholders = ','.join(['?' for _ in used_ids])
                            self.log(f"Running DELETE FROM stock WHERE id IN ({placeholders}) with params {tuple(used_ids)}")
                            cur = conn.execute(f"DELETE FROM stock WHERE id IN ({placeholders})", tuple(used_ids))
                            conn.commit()
                            self.log(f"🗑️ Removed {conn.total_changes} used sheet(s)")
                            # Log all stock for this material after deletion
                            conn2 = get_connection()
                            rows = conn2.execute("SELECT id, type, width, height FROM stock WHERE material = ?", (material,)).fetchall()
                            self.log(f"Stock for {material} after deletion:")
                            for row in rows:
                                self.log(f"  id={row['id']} type={row['type']} {row['width']}x{row['height']}")
                            # Warn if any deleted IDs are still present
                            for deleted_id in used_ids:
                                if any(row['id'] == deleted_id for row in rows):
                                    self.log(f"⚠️ Deleted id {deleted_id} is still present in stock!")
                            conn2.close()
                        else:
                            self.log("No used stock was removed from DB.")

                        # --- SAVE OFFCUTS ---
                        for i, bin in enumerate(packer):
                            mat = self.current_order_list[0][4]
                            offcuts = extract_offcuts_from_bin(bin, mat, f"sheet_{i+1}")
                            for w, h, src in offcuts:
                                save_offcut(w, h, mat, src)
                        self.log("♻️ Offcuts saved, used sheets removed")

                    except Exception as e:
                        conn.rollback()
                        self.log(f"❌ DB Error: {str(e)}")
                    finally:
                        conn.close()

                    # Refresh stock UI
                    self.refresh_stock()

            except Exception as e:
                self.log(f"❌ Error: {str(e)}")

        thread = threading.Thread(target=target, daemon=True)
        thread.start()

    def show_layout(self):
        if hasattr(self, 'packer') and len(self.packer) > 0:
            visualize_sheet(0, self.packer, "Optimized Layout")
        else:
            messagebox.showwarning("No Layout", "Run optimizer first")

    def save_layout_as_png(self):
        if not hasattr(self, 'packer') or len(self.packer) == 0:
            messagebox.showwarning("No Layout", "Run optimizer first")
            return

        try:
            import matplotlib.pyplot as plt
            for i, bin in enumerate(self.packer):
                fig, ax = plt.subplots(1, figsize=(12, 8))
                ax.set_xlim(0, bin.width)
                ax.set_ylim(0, bin.height)
                ax.set_title(f"Cutting Layout - Sheet {i+1}\n{bin.width}mm × {bin.height}mm")
                ax.set_xlabel("Width (mm)")
                ax.set_ylabel("Height (mm)")
                ax.grid(True, linestyle='--', alpha=0.5)

                for rect in bin:
                    ax.add_patch(plt.Rectangle(
                        (rect.x, rect.y), rect.width, rect.height,
                        edgecolor='black',
                        facecolor='skyblue',
                        linewidth=1.5
                    ))
                    plt.text(
                        rect.x + rect.width / 2, rect.y + rect.height / 2,
                        f"{rect.width}×{rect.height}",
                        ha='center', va='center', fontsize=10, weight='bold'
                    )

                total_area = bin.width * bin.height
                used_area = sum(r.width * r.height for r in bin)
                waste_pct = (total_area - used_area) / total_area * 100
                plt.text(10, 10, f"Waste: {waste_pct:.1f}%", fontsize=12, bbox=dict(facecolor='yellow', alpha=0.7))

                plt.tight_layout()
                filename = f"output/cutting_layout_sheet_{i+1}.png"
                fig.savefig(filename, dpi=150, bbox_inches='tight')
                plt.close(fig)

            self.log(f"🖼️ Saved {len(self.packer)} layout(s) as PNG")
            messagebox.showinfo("Saved", f"Saved {len(self.packer)} sheet(s) as PNG!")
        except Exception as e:
            self.log(f"❌ Failed to save PNG: {str(e)}")

    def save_layout_as_pdf(self):
        if not hasattr(self, 'packer') or len(self.packer) == 0:
            messagebox.showwarning("No Layout", "Run optimizer first")
            return

        try:
            import matplotlib.pyplot as plt
            from matplotlib.backends.backend_pdf import PdfPages
            pdf_path = "output/cutting_layout.pdf"
            with PdfPages(pdf_path) as pdf:
                for i, bin in enumerate(self.packer):
                    fig, ax = plt.subplots(1, figsize=(12, 8))
                    ax.set_xlim(0, bin.width)
                    ax.set_ylim(0, bin.height)
                    ax.set_title(f"Cutting Layout - Sheet {i+1}\n{bin.width}mm × {bin.height}mm")
                    ax.set_xlabel("Width (mm)")
                    ax.set_ylabel("Height (mm)")
                    ax.grid(True, linestyle='--', alpha=0.5)

                    for rect in bin:
                        ax.add_patch(plt.Rectangle(
                            (rect.x, rect.y), rect.width, rect.height,
                            edgecolor='black',
                            facecolor='lightgreen',
                            linewidth=1.5
                        ))
                        plt.text(
                            rect.x + rect.width / 2, rect.y + rect.height / 2,
                            f"{rect.width}×{rect.height}",
                            ha='center', va='center', fontsize=10, weight='bold'
                        )

                    total_area = bin.width * bin.height
                    used_area = sum(r.width * r.height for r in bin)
                    waste_pct = (total_area - used_area) / total_area * 100
                    plt.text(10, 10, f"Waste: {waste_pct:.1f}%", fontsize=12, bbox=dict(facecolor='orange', alpha=0.7))

                    plt.tight_layout()
                    pdf.savefig(fig)
                    plt.close(fig)

            self.log(f"📄 Layout saved as {pdf_path} ({len(self.packer)} sheet(s))")
            messagebox.showinfo("Saved", f"Layout saved as PDF with {len(self.packer)} pages!")
        except Exception as e:
            self.log(f"❌ Failed to save PDF: {str(e)}")

    def on_stock_double_click(self, event):
        selected = self.stock_tree.selection()
        if not selected:
            return

        item = self.stock_tree.item(selected[0])
        stock_id = item['values'][0]

        # Reload full stock data with shape
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT id, width, height, material, type, shape FROM stock WHERE id = ?", (stock_id,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            messagebox.showerror("Error", "Stock not found")
            return

        stock_item = dict(row)
        if stock_item['shape'] is not None:
            try:
                stock_item['shape_data'] = json.loads(stock_item['shape'])
            except (json.JSONDecodeError, TypeError):
                stock_item['shape_data'] = None
        else:
            stock_item['shape_data'] = None

        width = stock_item['width']
        height = stock_item['height']
        shape_data = stock_item.get('shape_data')

        self.plot_stock_preview(stock_item, width, height, shape_data)

    def plot_stock_preview(self, stock_item, width, height, shape_data):
        import matplotlib.pyplot as plt
        from matplotlib.patches import Polygon, Rectangle

        fig, ax = plt.subplots(1, figsize=(8, 8))

        if shape_data and shape_data.get('points'):
            points = shape_data['points']
            poly = Polygon(points, closed=True, edgecolor='black', facecolor='lightcoral', alpha=0.8)
            ax.add_patch(poly)
            title = f"Irregular Offcut: {stock_item['id']}\n{width}×{height} mm"
        else:
            rect = Rectangle((0, 0), width, height, edgecolor='black', facecolor='skyblue', alpha=0.8)
            ax.add_patch(rect)
            title = f"Stock: {stock_item['id']}\n{width}×{height} mm ({stock_item['material']})"

        ax.set_xlim(0, max(width, height))
        ax.set_ylim(0, max(width, height))
        ax.set_title(title)
        ax.set_xlabel("Width (mm)")
        ax.set_ylabel("Height (mm)")
        ax.grid(True, linestyle='--', alpha=0.5)
        ax.set_aspect('equal')

        plt.tight_layout()
        plt.show()

    def log(self, msg):
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)


if __name__ == "__main__":
    root = tk.Tk()
    app = GlassOptimizerApp(root)
    root.mainloop()