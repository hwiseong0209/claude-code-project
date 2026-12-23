"""본주 차트로 자리, 매매는 레버리지. 수익 = 배수 x 본주 움직임 - 수수료 0.2%. pipe 결과(본주)에 배수만 다시 계산"""
import sys, numpy as np, pandas as pd
def lev(y, k):
    y = y.copy()
    for n in ("닿", "반", "끝", "깊닿", "깊반", "깊끝"): y[n] = (y[n] + .002) * k - .002; y["r" + n] = (y["r" + n] + .002) * k - .002
    return y
