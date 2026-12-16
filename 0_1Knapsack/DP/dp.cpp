#include <sstream>
#include <iostream>
#include <fstream>
#include <vector>
#include <chrono>
#include <algorithm>
#include <iomanip>
using namespace std;


bool readFile(const string& instanceFile, const string& itemsFile, const string& targetID, int& n, int& W,vector<int>& value, vector<int>& weight) {

    // Read instance information
    ifstream instances(instanceFile);
    if (!instances) return false;

    string line;
    getline(instances, line); // Skip header

    bool found = false;

    while (getline(instances, line)) {
        stringstream ss(line);

        string id, family, nStr, replicate, capacity;

        getline(ss, id, ',');
        getline(ss, family, ',');
        getline(ss, nStr, ',');
        getline(ss, replicate, ',');
        getline(ss, capacity, ',');

        if (id == targetID) {
            n = stoi(nStr);
            W = stoi(capacity);
            found = true;
            break;
        }
    }

    instances.close();

    if (!found) return false;

    // Read corresponding items
    ifstream items(itemsFile);
    if (!items) return false;

    value.assign(n + 1, 0);
    weight.assign(n + 1, 0);

    getline(items, line); // Skip header

    int count = 0;

    while (getline(items, line)) {
        stringstream ss(line);

        string id, indexStr, weightStr, profitStr;

        getline(ss, id, ',');
        getline(ss, indexStr, ',');
        getline(ss, weightStr, ',');
        getline(ss, profitStr, ',');

        if (id == targetID) {
            int index = stoi(indexStr);

            if (index < 1 || index > n)
                return false;

            weight[index] = stoi(weightStr);
            value[index] = stoi(profitStr);
            count++;
        }
    }

    items.close();

    return count == n;
}


// Fills the table.
// dp[i][j] = best value using the first i items with capacity j
// Base cases: row 0 and column 0 are 0.
vector<vector<long long>> buildTable(int n, int W,
                                     const vector<int>& value,
                                     const vector<int>& weight) {
    vector<vector<long long>> dp(n + 1, vector<long long>(W + 1, 0));

    for (int i = 1; i <= n; i++) {
        for (int j = 0; j <= W; j++) {
            dp[i][j] = dp[i - 1][j];                  // do not take item i
            if (weight[i] <= j) {                     // take item i if it fits
                long long take = dp[i - 1][j - weight[i]] + value[i];
                if (take > dp[i][j]) {
                    dp[i][j] = take;
                }
            }
        }
    }
    return dp;
}

// Goes back from dp[n][W] to find the chosen items (returned in increasing order).
vector<int> findItems(int n, int W,
                      const vector<vector<long long>>& dp,
                      const vector<int>& weight) {
    vector<int> chosen;
    int j = W;
    for (int i = n; i >= 1; i--) {
        if (dp[i][j] != dp[i - 1][j]) {   // item i was taken
            chosen.push_back(i);
            j = j - weight[i];
        }
    }
    // we collected them from n down to 1, so reverse
    vector<int> result(chosen.rbegin(), chosen.rend());
    return result;
}

// Solves one instance. Returns the optimal value and fills "chosen".
long long knapsack(int n, int W, const vector<int>& value, const vector<int>& weight, vector<int>& chosen) {
    vector<vector<long long>> dp = buildTable(n, W, value, weight);
    chosen = findItems(n, W, dp, weight);
    return dp[n][W];
}

void printResult(const string& name, int n, int W, long long best,
                 const vector<int>& chosen, double seconds) {
    cout << "File: " << name << endl;
    cout << "n = " << n << ", W = " << W << endl;
    cout << "Optimal value: " << best << endl;
    cout << "Selected items:";
    for (int k = 0; k < (int)chosen.size(); k++) cout << " " << chosen[k];
    cout << endl;
    cout << "Time: " << seconds << " s" << endl << endl;
}

int topDown(int i, int capacity,
            const vector<int>& value, const vector<int>& weight,
            vector<vector<int>>& memo) {
    if (i == 0 || capacity == 0) return 0;
    if (memo[i][capacity] != -1) return memo[i][capacity];

    int best = topDown(i - 1, capacity, value, weight, memo);
    if (weight[i] <= capacity)
        best = max(best, value[i] + topDown(i - 1, capacity - weight[i],
                                           value, weight, memo));
    return memo[i][capacity] = best;
}

vector<int> findTopDownItems(int n, int capacity,
                             const vector<int>& value, const vector<int>& weight,
                             vector<vector<int>>& memo) {
    vector<int> chosen;
    for (int i = n; i >= 1; i--) {
        if (topDown(i, capacity, value, weight, memo) !=
            topDown(i - 1, capacity, value, weight, memo)) {
            chosen.push_back(i - 1);
            capacity -= weight[i];
        }
    }
    reverse(chosen.begin(), chosen.end());
    return chosen;
}

bool readInstanceID(const string& instanceFile, int index, string& targetID) {
    ifstream instances(instanceFile);
    if (!instances) return false;

    string line;
    getline(instances, line);
    for (int i = 0; i < index; i++) {
        if (!getline(instances, line)) return false;
    }
    stringstream row(line);
    return static_cast<bool>(getline(row, targetID, ','));
}

int runTopDownBenchmark() {
    const int sizes[] = {10, 20, 30, 50, 75, 100, 150, 250, 400, 650,
                         1000, 1600, 2500, 4000, 10000};
    const string dataRoots[] = {"data/", "../data/", "../../data/"};
    string dataRoot;
    for (const string& root : dataRoots) {
        ifstream probe(root + "knapsack_n0010/instances_n0010.csv");
        if (probe) {
            dataRoot = root;
            break;
        }
    }
    if (dataRoot.empty()) {
        cerr << "Cannot locate data directory. Run from the repository root or "
                "0_1Knapsack/DPBottomUp." << endl;
        return 1;
    }

    ofstream results("results_dp.csv");
    ofstream summary("summary_dp.csv");
    ofstream solutions("solutions_dp.csv");
    if (!results || !summary || !solutions) {
        cerr << "Cannot create benchmark output files in the current directory." << endl;
        return 1;
    }

    results << "instance,n,W,algorithm,value,avg_time_us,runs\n" << fixed << setprecision(0);
    summary << "n,TopDown_avg_us,BottomUp_avg_us,TopDown_status,BottomUp_status\n";
    solutions << "instance,algorithm,value,items\n";
    const int runs = 3;

    for (int size : sizes) {
        string tag = to_string(size);
        while (tag.size() < 4) tag = "0" + tag;
        const string dataDir = dataRoot + "knapsack_n" + tag + "/";
        const string instanceFile = dataDir + "instances_n" + tag + ".csv";
        const string itemsFile = dataDir + "items_n" + tag + ".csv";

        long long topDownTimeSum = 0, bottomUpTimeSum = 0;
        int topDownCompleted = 0, bottomUpCompleted = 0;
        string topDownFailure, bottomUpFailure;
        for (int k = 1; k <= 5; k++) {
            string instanceID;
            int n, W;
            vector<int> value, weight, chosen;
            if (!readInstanceID(instanceFile, k, instanceID) ||
                !readFile(instanceFile, itemsFile, instanceID, n, W, value, weight)) {
                cerr << "Cannot load instance " << k << " from " << dataDir << endl;
                return 1;
            }

            const string label = "n" + tag + "_P" + to_string(k);
            const string prefix = label + "," + to_string(n) + "," + to_string(W) + ",";

            const long long cells = (long long)(n + 1) * (W + 1);
            if (cells * sizeof(int) > 500000000LL) {
                results << prefix << "TopDown,memory_limit,-,0\n";
                topDownFailure = "memory_limit";
            } else {
                long long totalTime = 0;
                int best = 0;
                vector<vector<int>> memo;
                for (int run = 0; run < runs; run++) {
                    auto start = chrono::steady_clock::now();
                    memo.assign(n + 1, vector<int>(W + 1, -1));
                    best = topDown(n, W, value, weight, memo);
                    totalTime += chrono::duration_cast<chrono::microseconds>(
                        chrono::steady_clock::now() - start).count();
                }
                const long long averageTime = totalTime / runs;
                results << prefix << "TopDown," << best << "," << averageTime << "," << runs << "\n";
                chosen = findTopDownItems(n, W, value, weight, memo);
                solutions << label << ",TopDown," << best << ",";
                for (int item : chosen) solutions << item << " ";
                solutions << "\n";
                topDownTimeSum += averageTime;
                topDownCompleted++;
            }

            if (cells * sizeof(long long) > 500000000LL) {
                results << prefix << "BottomUp,memory_limit,-,0\n";
                bottomUpFailure = "memory_limit";
            } else {
                long long totalTime = 0;
                long long best = 0;
                vector<vector<long long>> table;
                for (int run = 0; run < runs; run++) {
                    auto start = chrono::steady_clock::now();
                    table = buildTable(n, W, value, weight);
                    best = table[n][W];
                    totalTime += chrono::duration_cast<chrono::microseconds>(
                        chrono::steady_clock::now() - start).count();
                }
                const long long averageTime = totalTime / runs;
                results << prefix << "BottomUp," << best << "," << averageTime << "," << runs << "\n";
                chosen = findItems(n, W, table, weight);
                solutions << label << ",BottomUp," << best << ",";
                for (int item : chosen) solutions << item - 1 << " ";
                solutions << "\n";
                bottomUpTimeSum += averageTime;
                bottomUpCompleted++;
            }
        }

        const string topDownStatus = topDownCompleted == 5 ? "ok" :
                                     topDownCompleted == 0 ? topDownFailure : "partial";
        const string bottomUpStatus = bottomUpCompleted == 5 ? "ok" :
                                      bottomUpCompleted == 0 ? bottomUpFailure : "partial";
        summary << size << ","
                << (topDownCompleted ? to_string(topDownTimeSum / topDownCompleted) : "") << ","
                << (bottomUpCompleted ? to_string(bottomUpTimeSum / bottomUpCompleted) : "") << ","
                << (topDownStatus.empty() ? "error" : topDownStatus) << ","
                << (bottomUpStatus.empty() ? "error" : bottomUpStatus) << "\n";
        results.flush();
        summary.flush();
    }

    cout << "DP benchmark complete. Open results_dp.csv, "
            "summary_dp.csv, and solutions_dp.csv." << endl;
    return 0;
}

int main(int argc, char* argv[]) {

    if (argc == 1)
        return runTopDownBenchmark();

    if (argc != 4) {
        cout << "Usage: knapsack.exe [instances.csv items.csv instance_ID]"
             << endl;
        return 1;
    }

    int n, W;
    vector<int> value, weight, chosen;

    string instanceID = argv[3];

    if (!readFile(argv[1], argv[2], instanceID,
                  n, W, value, weight)) {

        cout << "Cannot read instance: "
             << instanceID << endl;

        return 1;
    }

    auto start = chrono::steady_clock::now();

    long long best = knapsack(n, W, value, weight, chosen);

    auto end = chrono::steady_clock::now();

    double seconds = chrono::duration<double>(end - start).count();

    printResult(instanceID, n, W, best, chosen, seconds);

    return 0;
}
