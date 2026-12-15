#ifndef FRACTIONAL_KNAPSACK_H
#define FRACTIONAL_KNAPSACK_H

#include <vector>

struct Item {
    int index;
    long long weight;
    long long profit;
};

struct Taken {
    int index;
    double fraction;
};

struct Result {
    double value = 0.0;
    std::vector<Taken> taken;
};

bool byProfit(const Item& a, const Item& b);
bool byWeight(const Item& a, const Item& b);
bool byRatio(const Item& a, const Item& b);

Result greedy(std::vector<Item> items,
              long long capacity,
              bool (*rule)(const Item&, const Item&));

#endif