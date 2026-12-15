// Runs the experiments
// Compile: g++ -O2 -std=c++17 main.cpp fractional_knapsack.cpp dataset_reader.cpp -o knapsack
// Run:     ./knapsack knapsack_n0010
#include "dataset_reader.h"
#include "fractional_knapsack.h"
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <string>
using namespace std;

int runFolder(string folder) {// Runs all the experiments for one dataset folder
    while (!folder.empty() && (folder.back() == '/' || folder.back() == '\\')) folder.pop_back();
    size_t pos = folder.rfind("knapsack_n");
    if (pos == string::npos) { cerr << "Folder name must look like knapsack_n****\n"; return 1; }
    string size = folder.substr(pos + 9);              // for example "n0010"

    ifstream instances(folder + "/instances_" + size + ".csv");
    ifstream itemsFile(folder + "/items_" + size + ".csv");
    if (!instances || !itemsFile) { cerr << "Cannot open the CSV files in " << folder << "\n"; return 1; }

    filesystem::create_directories("results");
    filesystem::create_directories("solutions");
    ofstream results("results/results_" + size + ".csv");      // value and time
    ofstream solutions("solutions/solutions_" + size + ".csv");  // selected items and fractions of each item
    if (!results || !solutions) {
        cerr << "Cannot create output files for " << folder << "\n";
        return 1;
    }
    results << "instance_id,n,strategy,value,items_taken,avg_time_us\n" << fixed << setprecision(4);
    solutions << "instance_id,strategy,item:fraction\n" << setprecision(6);

    const char* names[3] = {"profit", "weight", "ratio"};
    bool (*rules[3])(const Item&, const Item&) = {byProfit, byWeight, byRatio};
    const int RUNS = 5;                                // repeat to average the time

    string header;
    getline(instances, header);                        // skip header lines
    getline(itemsFile, header);

    double totalValue[3] = {0, 0, 0}, totalTime[3] = {0, 0, 0};
    int count = 0;
    Instance p;
    while (readInstance(instances, itemsFile, p)) {
        count++;
        for (int s = 0; s < 3; s++) {
            Result r;
            auto start = chrono::steady_clock::now();  // time only the algorithm
            for (int k = 0; k < RUNS; k++) r = greedy(p.items, p.capacity, rules[s]);
            auto end = chrono::steady_clock::now();
            double us = chrono::duration<double, micro>(end - start).count() / RUNS;

            totalValue[s] += r.value;
            totalTime[s] += us;
            results << p.id << ',' << p.n << ',' << names[s] << ',' << r.value << ','
                    << r.taken.size() << ',' << us << '\n';
            solutions << p.id << ',' << names[s] << ',';
            for (const Taken& t : r.taken) solutions << t.index << ':' << t.fraction << ';';
            solutions << '\n';
        }
    }
    if (count == 0) { cerr << "No puzzles found\n"; return 1; }
    cout << "Size " << size << " (" << count << " puzzles)\n";
    for (int s = 0; s < 3; s++)                        // compare quality and speed
        cout << names[s] << ": average value " << fixed << setprecision(2) << totalValue[s] / count
             << " (" << 100 * totalValue[s] / totalValue[2] << "% of ratio), average time "
             << totalTime[s] / count << " us\n";
    return 0;
}

int main(int argc, char* argv[]) {
    if (argc > 1) return runFolder(argv[1]);

    const string DATA = "../data/";
    const char* sizes[] = {"0010", "0020", "0030", "0050", "0075", "0100", "0150", "0250",
                           "0400", "0650", "1000", "1600", "2500", "4000", "10000"};
    for (const char* s : sizes)
        runFolder(DATA + "knapsack_n" + s);
    return 0;
}
