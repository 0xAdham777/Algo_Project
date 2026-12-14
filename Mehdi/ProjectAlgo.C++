#include <sstream>
#include <iostream>
#include <fstream>
#include <vector>
#include <chrono>
using namespace std;


bool readFile(const string& instanceFile,
              const string& itemsFile,
              const string& targetID,
              int& n, int& W,
              vector<int>& value,
              vector<int>& weight) {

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
long long knapsack(int n, int W,
                   const vector<int>& value, const vector<int>& weight,
                   vector<int>& chosen) {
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


int main(int argc, char* argv[]) {

    if (argc != 4) {
        cout << "Usage: knapsack.exe "
             << "instances.csv items.csv instance_ID"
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
