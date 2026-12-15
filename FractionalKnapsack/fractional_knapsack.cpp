// The three greedy strategies
#include "fractional_knapsack.h"
#include <algorithm>
using namespace std;

// ---------- The three sorting rules (the ONLY difference between strategies) ----------
// Ties are broken by item number, so every run gives the same answer.
bool byProfit(const Item& a, const Item& b) {          // highest profit first
    if (a.profit != b.profit) return a.profit > b.profit;
    return a.index < b.index;
}
bool byWeight(const Item& a, const Item& b) {          // lowest weight first
    if (a.weight != b.weight) return a.weight < b.weight;
    return a.index < b.index;
}
bool byRatio(const Item& a, const Item& b) {           // highest profit/weight first
    // a.p/a.w > b.p/b.w rewritten without division, to avoid rounding errors
    long long left = a.profit * b.weight, right = b.profit * a.weight;
    if (left != right) return left > right;
    return a.index < b.index;
}

// ---------- The greedy algorithm, shared by all three strategies ----------
// items is passed by value: each strategy sorts its own fresh copy.
Result greedy(vector<Item> items, long long capacity, bool (*rule)(const Item&, const Item&)) {
    sort(items.begin(), items.end(), rule);            // O(n log n)
    Result r;
    long long remaining = capacity;                    // free space left in the bag
    for (const Item& it : items) {                     // O(n)
        if (remaining <= 0) break;                     // bag is full
        if (it.weight <= remaining) {                  // fits: take all of it
            r.taken.push_back({it.index, 1.0});
            r.value += it.profit;
            remaining -= it.weight;
        } else {                                       // does not fit: take a part
            double f = double(remaining) / it.weight;
            r.taken.push_back({it.index, f});
            r.value += it.profit * f;
            remaining = 0;
        }
    }
    return r;
}
