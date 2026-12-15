#ifndef DATASET_READER_H
#define DATASET_READER_H

#include "fractional_knapsack.h"

#include <fstream>
#include <string>

struct Instance {
    std::string id;
    int n;
    long long capacity;
    std::vector<Item> items;
};

bool readInstance(std::ifstream& instances,
                  std::ifstream& itemsFile,
                  Instance& out);

#endif