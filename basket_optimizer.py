"""Compare complete shopping lists. Monetary values are integer euro cents."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import product
from math import prod
from decimal import Decimal, ROUND_HALF_UP
import streamlit as st
from product_prices import availability
from shopping_ui import highlight


def cents(x):
    return int((Decimal(str(x))*100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


@dataclass(frozen=True)
class Offer:
    ident: int
    name: str
    need: int
    shop: str
    order: int
    size: int
    price: int
    note: str = "Entered price · verify availability"

    @property
    def packs(self):
        return (self.need + self.size - 1) // self.size

    @property
    def cost(self):
        return self.packs * self.price


def choices(rows, selected, results, saved):
    """Offer one complete source per part, never combining incompatible packs."""
    options = []
    missing = []
    for ident, name, need in rows:
        possible = {}
        checked = set()
        for (part,shop,sku,note,url), result in results.items():
            if name != part:
                continue
            checked.add(shop)
            if availability(result, need)[1]:
                order = saved.get(("order",ident,shop), 1)
                possible[shop] = Offer(ident,name,need,shop,order,1,cents(result[0]),note)
        shop,order,size,price = selected[ident]
        # A stale selected price cannot override a failed or insufficient stock check.
        if price is not None and shop not in checked:
            possible[shop] = Offer(ident,name,need,shop,order,size,cents(price))
        if not possible:
            missing.append(name)
        options.append(list(possible.values()))
    return options, missing


def group(lines):
    orders = defaultdict(list)
    for line in lines:
        orders[(line.shop,line.order)].append(line)
    return {(shop,num,tuple((i.name,i.packs,i.size,i.cost) for i in items)):items
            for (shop,num),items in orders.items()}


def compare(plans, fees, mode, penalty=0):
    """Ignore incomplete totals. Count a delivery fee once per distinct order."""
    complete = []
    for lines,orders in plans:
        if any(fees.get(key) is None for key in orders):
            continue
        shipping = sum(fees[k] for k in orders)
        total = sum(i.cost for i in lines) + shipping
        n = len(orders)
        if mode == "Fewest orders":
            priority = (n,total)
        elif mode == "Balanced":
            priority = (total + (n-1)*penalty,n,total)
        else:
            priority = (total,n)
        complete.append((priority,total,shipping,lines,orders))
    return sorted(complete,key=lambda x:x[0])


def apply_plan(lines, fees):
    saved = st.session_state["order_quotes"]
    def assign(key,value):
        saved[key] = value
        st.session_state["order_"+str(key)] = value
    for i in lines:
        key = (i.ident,i.shop,i.order)
        assign(("shop",i.ident),i.shop)
        assign(("order",i.ident,i.shop),i.order)
        assign(("size",key),i.size)
        assign(("price",key,i.size),i.price/100)
    for key in group(lines):
        if not saved.get(("estimate",key[0],key[1]),False):
            assign(("ship",key),fees[key]/100)
    st.session_state["order_applied"] = True


def planner(rows, selected, current, field, order_total, money, budget, currency):
    if st.session_state.pop("order_applied",False):
        st.success("Plan applied. Review the selected offers and delivery fees before checkout.")
    with st.container():
        st.caption("Compares the latest retailer checks with your selected manual offers. "
                   "One source per component. Checked listings need enough stock. "
                   "A fresh check replaces a manual quote for the same listing in this comparison.")
        saved = st.session_state["order_quotes"]
        options, missing = choices(rows,selected,st.session_state.get("product_results",{}),saved)
        if missing:
            st.info("Still need an offer for " + ", ".join(missing) +
                    ". Check retailer prices or enter a verified offer in Offers.")
            return
        if prod(map(len,options)) > 4096:
            st.warning("Too many combinations. Narrow the offers to compare at most 4,096 baskets.")
            return
        plans = [(lines,group(lines)) for lines in product(*options)]
        unique = {key:items for _,orders in plans for key,items in orders.items()}
        fees = {}
        for key,items in unique.items():
            store,number,_ = key
            if key in current and current[key] is not None:
                fees[key] = current[key]
            elif store == "GoTronic" and saved.get(("estimate",store,number)):
                fees[key] = order_total([i.cost for i in items],None,True)[1]
            else:
                fees[key] = None
        pending = [key for key,fee in fees.items() if fee is None and key not in current]
        if pending:
            st.markdown("**Delivery for alternative orders**")
            st.caption("Use the checkout fee for each combination. Leave unknown fees blank. "
                       "Enter zero only for free delivery.")
            for key in pending:
                label = f"{key[0]} #{key[1]} · " + ", ".join(f"{i.packs} × {i.name}" for i in unique[key])
                value = field(st.number_input,label+" · shipping €",("ship",key),None,
                              min_value=0.0,step=0.01,placeholder="Unknown")
                if value is not None:
                    fees[key] = cents(value)
        mode = st.segmented_control("Optimise for",["Lowest delivered cost","Fewest orders","Balanced"],default="Lowest delivered cost")
        penalty = 0
        if mode == "Balanced":
            penalty = cents(st.number_input("Value of avoiding one extra order (€)",min_value=0.,value=3.,step=.5))
            st.caption("This preference only affects ranking. It is never added to your bill.")
        ranked = compare(plans,fees,mode,penalty)
        st.caption(f"{len(ranked)} of {len(plans)} baskets have complete prices and delivery fees.")
        if len(ranked)<len(plans):
            st.info("Incomplete baskets are excluded. Fill missing fees here or on the Delivery tab.")
        if not ranked:
            return
        _,total,shipping,lines,orders = ranked[0]
        highlight(total, shipping, orders, money, mode)
        if len(ranked)>1 and mode == "Lowest delivered cost":
            gap = ranked[1][1] - total
            st.caption(f"{money(gap)} less than the next fully quoted basket." if gap else "Two or more baskets share the lowest delivered cost.")
        if currency == "EUR" and total > cents(budget):
            st.warning(f"{money(total-cents(budget))} above your budget.")
        for key,items in orders.items():
            st.markdown(f"**{key[0]} · Order {key[1]}** · Delivery {money(fees[key])}")
            for i in items:
                st.write(f"{i.name} · {i.packs} pack(s) of {i.size} · {money(i.cost)}")
                st.caption(i.note)
        if len(ranked)>1:
            st.dataframe([{"Orders":len(o),"Retailers":" + ".join(f"{k[0]} #{k[1]}" for k in o),
                           "Parts":money(t-s),"Delivery":money(s),"Total":money(t)}
                          for _,t,s,ls,o in ranked[:5]],hide_index=True)
        st.button("Apply suggested basket",on_click=apply_plan,args=(lines,fees),type="primary",
                  help="Replaces selected offers in the planner. Does not place any order.")
