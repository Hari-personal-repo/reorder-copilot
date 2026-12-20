"""
Reorder Copilot - Agent that helps to determine the quantity of SKU that needs to be ordered, based on budget, truck capacity and inventory

"""


from pulp import *
import math

#Calculating big M

def calc_M(moq, dr, lt, rp, ss, st, so, idx, cp):
    gap = {}
    for i in idx:
        gap[i] = (dr[i] * (lt[i] + rp) + ss[i] - st[i] - so[i])
    M = {}
    for i in idx:
        if moq[i] > gap[i]:
            M[i] = moq[i]
        else:
            M[i] = gap[i]
    for i in idx:
        M[i] = math.ceil(M[i]/cp[i])

    return M

#-----------------------------------------------------------
#Define problem
#-----------------------------------------------------------

prob = LpProblem("reorder-copilot", LpMinimize)

#-----------------------------------------------------------
#Sets
#-----------------------------------------------------------

idx = ["1", "2", "3"]

#-----------------------------------------------------------
#Parameters
#-----------------------------------------------------------

cp = {"1": 2, "2": 4, "3": 6}
dr = {"1": 4, "2": 5, "3": 6}
lt = {"1": 1, "2": 2, "3": 3}
ss = {"1": 5, "2": 15, "3": 25}
st = {"1": 5, "2": 25, "3": 20}
so = {"1": 2, "2": 0, "3": 0}
moq = {"1": 8, "2": 8, "3": 6}
w = {"1": 50, "2": 100, "3": 200}
c = {"1": 10, "2": 20, "3": 30}
sp = {"1": 20, "2": 50, "3": 35}
rp = 2
M_packs = calc_M(moq, dr, lt, rp, ss, st, so, idx, cp)


budget = 1500
capacity = 20000

rel_gap = 0.0
abs_gap = 0.0

#-----------------------------------------------------------
#Variables
#-----------------------------------------------------------

q = prob.add_variable_dict("q", idx, cat=LpInteger, lowBound=0)
y = prob.add_variable_dict("y", idx, cat=LpBinary)
s = prob.add_variable_dict("s", idx, lowBound=0)

#-----------------------------------------------------------
#Constraints
#-----------------------------------------------------------

#1) Shortage

for i in idx:
    prob += ((dr[i] * (lt[i] + rp)) + ss[i] - st[i] - so[i] - (q[i] * cp[i])) <= s[i]

#2) MOQ

for i in idx:
    prob += (moq[i] * y[i]) <= (q[i] * cp[i]) 

#3) Fixed charge link(No fixed charge used in objective)

for i in idx:
    prob += q[i] <= (M_packs[i] * y[i])

#4) Budget

prob += lpSum((q[i] * cp[i] * c[i]) for i in idx) <= budget

#5) Capacity

prob += lpSum((q[i] * cp[i] * w[i]) for i in idx) <= capacity


#-----------------------------------------------------------
#Objective
#-----------------------------------------------------------

prob += (lpSum((q[i] * cp[i] * c[i] for i in idx)) + lpSum((s[i] * (c[i] + sp[i])) for i in idx))

#Writing the problem

prob.writeLP("roerderCopilotLP.lp")

#Solving

stats = prob.solve(COIN_CMD(msg=False, gapRel=rel_gap, gapAbs=abs_gap))

print("Status: ", stats.status_str)

#Printing the dvs

for v in prob.variables():
    print(v.name, "=", v.varValue)

#Objective values

print("The Objective value is: ", value(prob.objective))
print("The cost is: ", lpSum(q[i].varValue * cp[i] * c[i] for i in idx))
print("The weight is: ", lpSum(q[i].varValue * cp[i] * w[i] for i in idx))
for i in idx:
    print(f"Units to order - SKU {i}: ", q[i].varValue * cp[i])