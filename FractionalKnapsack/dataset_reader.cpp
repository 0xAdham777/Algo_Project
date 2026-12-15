// Dataset reading
#include "dataset_reader.h"
#include <sstream>
#include <stdexcept>
using namespace std;

// Splits one line at the commas.
static vector<string> split(const string& line) {
    vector<string> parts; string p; stringstream ss(line);
    while (getline(ss, p, ',')) parts.push_back(p);
    return parts;
}

bool readInstance(ifstream& instances, ifstream& itemsFile, Instance& out) {
    string line;
    if (!getline(instances, line)) return false;
    vector<string> f = split(line);       // id, family, n, replicate, capacity
    if (f.size() < 5) return false;
    out.id = f[0];
    out.n = stoi(f[2]);
    out.capacity = stoll(f[4]);

    // Both files are in the same order, so the next n lines are this puzzle's items.
    out.items.clear();
    for (int i = 0; i < out.n; i++) {
        if (!getline(itemsFile, line)) throw runtime_error("Missing items");
        vector<string> g = split(line);   // id, item_index, weight, profit
        if (g.size() < 4 || g[0] != out.id) throw runtime_error("Order mismatch at " + out.id);
        out.items.push_back({stoi(g[1]), stoll(g[2]), stoll(g[3])});
    }
    return true;
}
