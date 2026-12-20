
Decision Variables:

q_i - int = whole case pack orders
y_i - binary = 1 is SKU i is ordered, else 0
s_i - non-negative real = Units short

All the variables >=0

Sets:
i ={Set of all the SKUs}

Parameters:

cp_i = No. of units in each case_pack of SKU i
sp_i = shortage_penalty
c_i = Unit cost of SKU i
dr_i = demand rate of SKU i
lt_i = Lead time of SKU i
rp = Review period
ss_i = Safety Stock of SKU i
st_i = On hand stock ok SKU i
so_i = On order stock of SKU i
MOQ_i = MOQ for SKU i
w_i = Unit weight of SKU i
Budget
Truck capacity

Objective:

Minimize [summation i=1 to N (q_i * cp_i * c_i)] + [summation i=1 to N (s_i * (sp_i + c_i))]

Constraints:

1) Shortage:

s_i >= (dr_i * (lt_i + rp)) + ss_i - st_i - so_i - (qi * cp_i) (for all i)

2) MOQ:

q_i * cp_i  >= MOQ_i * y_i (for all i)

3) Total spend:

summation i=1 to N (q_i * cp_i * c_i) <= Budget

4) Truck capacity:

summation i=1 to N (q_i * cp_i * w_i) <= Truck capacity

5) Fixed charge link:

q_i * cp_i <= M_i * y_i (for all i)
