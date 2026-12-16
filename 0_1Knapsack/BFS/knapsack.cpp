#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <queue>
#include <chrono>
#include <stdexcept>
using namespace std;

const int REPS = 3;     // each problem is run 3 times, we keep the average

int n, W;               // number of items, bag capacity
vector<int> v, w;       // values (profit) and weights

// ---------- Read problem number k from the two CSV files ----------
void loadProblem(string instFile, string itemsFile, int k) {
    string line, id, family, nStr, rep, capStr;

    ifstream f1(instFile);
    if (!f1) throw runtime_error("Cannot open instances file: " + instFile);
    getline(f1, line);                          // skip the titles
    for (int r = 0; r < k; r++) {
        if (!getline(f1, line))
            throw runtime_error("Instance " + to_string(k) + " not found in " + instFile);
    }
    stringstream ss(line);
    getline(ss, id, ',');
    getline(ss, family, ',');
    getline(ss, nStr, ',');
    getline(ss, rep, ',');
    getline(ss, capStr, ',');
    n = stoi(nStr);
    W = stoi(capStr);

    v.clear(); w.clear();
    ifstream f2(itemsFile);
    if (!f2) throw runtime_error("Cannot open items file: " + itemsFile);
    getline(f2, line);                          // skip the titles
    while (getline(f2, line)) {
        stringstream s2(line);
        string itemId, idx, weight, profit;
        getline(s2, itemId, ',');
        getline(s2, idx, ',');
        getline(s2, weight, ',');
        getline(s2, profit, ',');
        if (itemId == id) {
            w.push_back(stoi(weight));
            v.push_back(stoi(profit));
        }
    }
    cout << "Problem " << id << "  n=" << n << "  W=" << W << endl;
}

// ---------- Limits for BFS (it explodes when n grows) ----------
chrono::steady_clock::time_point deadline;
bool timedOut = false;      // BFS stopped: more than 5 seconds
bool memStop = false;       // BFS stopped: the queue became too big
long long steps = 0;

bool checkTime() {          // looks at the clock every 4096 steps (the clock is slow)
    if ((++steps & 4095) == 0 && chrono::steady_clock::now() > deadline)
        timedOut = true;
    return timedOut;
}

// ---------- BFS: explore the decision tree level by level ----------
struct State {
    int i;                      // items already decided
    int cap;                    // space left in the bag
    int val;                    // value collected so far
    unsigned long long mask;    // bit i = 1 means item i is taken
};

int bfs(unsigned long long &bestMask) {
    int best = 0;
    bestMask = 0;
    queue<State> q;
    q.push({0, W, 0, 0});                                   // start: nothing decided

    while (!q.empty()) {
        if (checkTime()) break;                             // more than 5 seconds: stop
        if (q.size() > 5000000) { memStop = true; break; }  // queue too big: stop

        State s = q.front();                                // take the oldest state
        q.pop();

        if (s.i == n) {                                     // all items are decided
            if (s.val > best) { best = s.val; bestMask = s.mask; }
            continue;
        }

        // child 1: skip item i
        q.push({s.i + 1, s.cap, s.val, s.mask});

        // child 2: take item i (only if it fits)
        if (w[s.i] <= s.cap)
            q.push({s.i + 1, s.cap - w[s.i], s.val + v[s.i],
                    s.mask | (1ULL << s.i)});
    }
    return best;
}

// ---------- Helpers ----------
vector<int> maskToItems(unsigned long long mask) {
    vector<int> items;
    for (int i = 0; i < n; i++)
        if ((mask >> i) & 1ULL) items.push_back(i);
    return items;
}

// A solution is valid if the weight fits and the value is correct
bool isValid(int value, vector<int> items) {
    int sw = 0, sv = 0;
    for (int i : items) { sw += w[i]; sv += v[i]; }
    return sw <= W && sv == value;
}

long long elapsed(chrono::steady_clock::time_point start) {
    auto end = chrono::steady_clock::now();
    return chrono::duration_cast<chrono::microseconds>(end - start).count();
}

// NEW: turn the list of chosen items into text, for example "0 2 5"
string listItems(vector<int> items) {
    string s;
    for (int i : items) s += to_string(i) + " ";
    return s;
}

// ---------- Main: BFS benchmark, 5 problems each, 3 runs per problem ----------
int main() {
    int sizes[] = {10, 20, 30, 50, 75, 100, 150, 250, 400, 650, 1000, 1600, 2500, 4000, 10000};

    const string dataRoots[] = {"data/", "../data/", "../../data/"};
    string dataRoot;
    for (const string &root : dataRoots) {
        ifstream probe(root + "knapsack_n0010/instances_n0010.csv");
        if (probe) {
            dataRoot = root;
            break;
        }
    }
    if (dataRoot.empty()) {
        cerr << "Cannot locate data directory. Run from the repository root or "
                "0_1Knapsack/BFS_DPTopDown." << endl;
        return 1;
    }

    ofstream out("results_soheib.csv");         // one line per problem (average of 3 runs)
    out << "instance,n,W,algorithm,value,avg_time_us,runs" << endl;

    ofstream sum("summary_soheib.csv");         // one line per size (ready for Excel)
    sum << "n,BFS_avg_us,BFS_status" << endl;

    ofstream sol("solutions_soheib.csv");       // NEW: the chosen items
    sol << "instance,algorithm,value,items" << endl;

    for (int sz : sizes) {
        string tag = to_string(sz);
        while (tag.size() < 4) tag = "0" + tag;
        string dataDir = dataRoot + "knapsack_n" + tag + "/";
        string instFile = dataDir + "instances_n" + tag + ".csv";
        string itemFile = dataDir + "items_n" + tag + ".csv";

        long long bfsSum = 0;                  // sum of the averages (for the size average)
        int bfsCount = 0;                      // how many problems finished
        string bfsFail = "";                   // why a problem did not finish

        for (int k = 1; k <= 5; k++) {
            loadProblem(instFile, itemFile, k);
            string pre = "n" + tag + "_P" + to_string(k) + "," +
                         to_string(n) + "," + to_string(W) + ",";

            // ----- BFS (3 runs) -----
            if (n > 60) {                           // the mask has only 64 bits
                out << pre << "BFS,skipped,-,0" << endl;
                bfsFail = "skipped";
            } else {
                long long total = 0;
                int r = 0;
                unsigned long long mask = 0;
                string fail = "";

                for (int rep = 0; rep < REPS; rep++) {
                    timedOut = false; memStop = false; steps = 0;
                    deadline = chrono::steady_clock::now() + chrono::seconds(5);
                    auto t = chrono::steady_clock::now();
                    r = bfs(mask);
                    long long us = elapsed(t);
                    if (memStop) { fail = "memory_limit"; break; }
                    if (timedOut) { fail = "timeout"; break; }
                    total += us;
                }

                if (fail == "memory_limit") {
                    out << pre << "BFS,memory_limit,-,0" << endl;
                    cout << "   BFS memory_limit" << endl;
                    bfsFail = fail;
                } else if (fail == "timeout") {
                    out << pre << "BFS,timeout,>5000000,0" << endl;
                    cout << "   BFS timeout" << endl;
                    bfsFail = fail;
                } else {
                    long long avg = total / REPS;
                    out << pre << "BFS," << r << "," << avg << "," << REPS << endl;
                    bfsSum += avg; bfsCount++;
                    if (!isValid(r, maskToItems(mask))) cout << "   PROBLEM: BFS solution is not valid" << endl;
                    sol << "n" << tag << "_P" << k << ",BFS," << r << "," << listItems(maskToItems(mask)) << endl;  // NEW
                }
            }
            out.flush();
        }

        // ----- one summary line for this size -----
        string bfsStatus = (bfsCount == 5) ? "ok" : (bfsCount == 0 ? bfsFail : "partial");
        sum << sz << ","
            << (bfsCount > 0 ? to_string(bfsSum / bfsCount) : string("")) << ","
            << bfsStatus << endl;
        sum.flush();
    }
    cout << "Done. Open summary_soheib.csv" << endl;
}
