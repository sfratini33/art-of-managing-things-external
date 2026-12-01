import tkinter as tk
from tkinter import messagebox
from datetime import datetime
import calendar

def _is_month_end(d):
    return d.day == calendar.monthrange(d.year, d.month)[1]


def _add_months(d, months, month_end):
    # Shift a date by whole months; keep it on the last day of the month when
    # the maturity date is a month end (Excel's coupon-date convention).
    y, m = divmod(d.month - 1 + months, 12)
    y, m = d.year + y, m + 1
    last = calendar.monthrange(y, m)[1]
    return d.replace(year=y, month=m, day=last if month_end else min(d.day, last))


def _days360_us(d1, d2):
    # 30/360 US (NASD) day count, Excel basis 0.
    day1, day2 = d1.day, d2.day
    feb_end1 = d1.month == 2 and _is_month_end(d1)
    feb_end2 = d2.month == 2 and _is_month_end(d2)
    if feb_end1 and feb_end2:
        day2 = 30
    if feb_end1:
        day1 = 30
    if day2 == 31 and day1 >= 30:
        day2 = 30
    if day1 == 31:
        day1 = 30
    return (d2.year - d1.year) * 360 + (d2.month - d1.month) * 30 + (day2 - day1)


def bond_price(settlement, maturity, rate, yield_val, redemption, frequency):
    # Clean price per 100 face value, as Excel's PRICE(..., basis=0) computes it.
    # Returns (clean_price, accrued_interest, dirty_price).
    if frequency not in (1, 2, 4):
        raise ValueError("Frequency must be 1, 2 or 4.")
    if maturity <= settlement:
        raise ValueError("Maturity must be after settlement.")
    if yield_val <= -frequency:
        raise ValueError("Yield is too negative for the given frequency.")

    step = 12 // frequency
    month_end = _is_month_end(maturity)

    # Walk back from maturity to find the coupon dates around settlement
    n_coupons = 1                      # coupons from the next coupon date to maturity
    ncd = maturity                     # next coupon date after settlement
    pcd = _add_months(maturity, -step, month_end)
    while pcd > settlement:
        n_coupons += 1
        ncd = pcd
        pcd = _add_months(maturity, -step * n_coupons, month_end)

    coupon = 100 * rate / frequency    # coupon per period per 100 face value
    e = 360 / frequency                # days in the coupon period (30/360)
    a = _days360_us(pcd, settlement)   # days from last coupon to settlement
    dsc = e - a                        # days from settlement to next coupon
    accrued_interest = coupon * a / e
    per = yield_val / frequency

    if n_coupons == 1:
        # Last coupon period: simple-interest discounting, as Excel does
        dirty_price = (coupon + redemption) / (1 + dsc / e * per)
    else:
        t0 = dsc / e                   # fraction of a period to the next coupon
        pv_coupons = sum(coupon / (1 + per) ** (k + t0) for k in range(n_coupons))
        pv_redemption = redemption / (1 + per) ** (n_coupons - 1 + t0)
        dirty_price = pv_coupons + pv_redemption

    clean_price = dirty_price - accrued_interest
    return clean_price, accrued_interest, dirty_price


def calculate_bond_price():
    try:
        # Inputs mimicking Excel's PRICE function (30/360 US day count, basis 0)
        settlement = datetime.strptime(entry_settlement.get(), "%Y-%m-%d")
        maturity = datetime.strptime(entry_maturity.get(), "%Y-%m-%d")
        rate = float(entry_rate.get())
        yield_val = float(entry_yield.get())
        redemption = float(entry_redemption.get())
        frequency = int(entry_freq.get())

        # The present value of the remaining cash flows is the dirty (full) price;
        # the clean price is the dirty price less the accrued interest.
        clean_price, accrued_interest, dirty_price = bond_price(
            settlement, maturity, rate, yield_val, redemption, frequency)

        lbl_clean_res.config(text=f"Clean Price: {clean_price:.4f}")
        lbl_dirty_res.config(text=f"Dirty Price: {dirty_price:.4f}")

    except Exception as e:
        messagebox.showerror("Input Error", f"Please check your entries: {e}")

# GUI Setup
root = tk.Tk()
root.title("Bond Price Calculator")

fields = [
    ("Settlement (YYYY-MM-DD):", "2024-01-01"),
    ("Maturity (YYYY-MM-DD):", "2029-01-01"),
    ("Rate (0.05 for 5%):", "0.05"),
    ("Yield (0.06 for 6%):", "0.06"),
    ("Redemption (per 100):", "100"),
    ("Frequency (1, 2, 4):", "2")
]

entries = []
for text, default in fields:
    frame = tk.Frame(root)
    frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
    lbl = tk.Label(frame, text=text, width=25)
    lbl.pack(side=tk.LEFT)
    ent = tk.Entry(frame)
    ent.insert(0, default)
    ent.pack(side=tk.RIGHT, expand=tk.YES, fill=tk.X)
    entries.append(ent)

(entry_settlement, entry_maturity, entry_rate, 
 entry_yield, entry_redemption, entry_freq) = entries

btn = tk.Button(root, text="Calculate", command=calculate_bond_price)
btn.pack(pady=10)

lbl_clean_res = tk.Label(root, text="Clean Price: ", font=('Helvetica', 10, 'bold'))
lbl_clean_res.pack()
lbl_dirty_res = tk.Label(root, text="Dirty Price: ", font=('Helvetica', 10, 'bold'))
lbl_dirty_res.pack()

root.mainloop()