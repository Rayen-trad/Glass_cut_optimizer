# utils/visualizer.py
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

def visualize_sheet(sheet_index, packer, title="Glass Sheet Layout"):
    if sheet_index >= len(packer):
        print("❌ Sheet index out of range.")
        return

    bin = packer[sheet_index]
    fig, ax = plt.subplots(1, figsize=(12, 8))
    ax.set_xlim(0, bin.width)
    ax.set_ylim(0, bin.height)
    ax.set_title(title)
    ax.set_xlabel("Width (mm)")
    ax.set_ylabel("Height (mm)")
    ax.grid(True, linestyle='--', alpha=0.5)

    total_used = sum(r.width * r.height for r in bin)
    total_area = bin.width * bin.height
    waste = total_area - total_used
    waste_pct = (waste / total_area) * 100

    # Draw each cut piece
    for rect in bin:
        ax.add_patch(Rectangle(
            (rect.x, rect.y), rect.width, rect.height,
            edgecolor='black', facecolor='skyblue', linewidth=1.2
        ))
        plt.text(
            rect.x + rect.width/2, rect.y + rect.height/2,
            f"{rect.width}×{rect.height}", ha='center', va='center', fontsize=9, weight='bold'
        )

    # Show waste
    plt.text(
        50, 50,
        f"Waste: {waste_pct:.1f}%",
        fontsize=11,
        bbox=dict(facecolor='yellow', alpha=0.7)
    )

    plt.tight_layout()
    plt.show()