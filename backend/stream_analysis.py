"""计算回放事件的 TPS、滑动平均与偏离提示。"""

from collections import deque
from statistics import fmean, pstdev
from time import monotonic


class StreamAnalysis:
    def __init__(self, seconds=5, size=5):
        self.seconds = seconds
        self.stars = deque(maxlen=size)
        self.times = deque()
        self.count = 0

    def record(self, stars, now=None):
        now = monotonic() if now is None else now
        while self.times and now - self.times[0] >= self.seconds:
            self.times.popleft()
        self.times.append(now)
        self.count += 1

        # 样本足够时，以加入当前事件前的窗口判断偏离。
        anomaly = False
        if len(self.stars) >= 3:
            deviation = pstdev(self.stars)
            anomaly = deviation > 0 and abs(stars - fmean(self.stars)) > 3 * deviation
        self.stars.append(stars)
        return {
            "count": self.count,
            "tps": round(len(self.times) / self.seconds, 2),
            "mean_stars": round(fmean(self.stars), 2),
            "anomaly": anomaly,
        }
