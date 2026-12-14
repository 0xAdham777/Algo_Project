

import matplotlib.pyplot as plt

n = [10, 20, 30, 50, 75, 100,150,250,400,650,1000,1600]
times = [0.0001232, 0.0001154,0.0012228, 0.003574, 0.0037775,0.0096023,0.0185437,0.0418957,0.107863,0.297114,0.951256,3.37675]

plt.plot(n, times, marker="o")

plt.title("Knapsack - Execution Time")
plt.xlabel("Number of Items (n)")
plt.ylabel("Execution Time (seconds)")

plt.grid(True)
plt.show()
