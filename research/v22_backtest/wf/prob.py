exec(open("/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/wf/boot.py").read().split("rep(\"v21 연구")[0])
for nm, r in (("워크포워드", rw), ("v21 실행 2010~", rx)):
    P = paths(r, 60); y1 = P[:, 251] - 1; y10 = P[:, -1] ** (1 / 10) - 1
    print(nm, "| 10년 연복리 66% 이상", f"{np.mean(y10 >= .66) * 100:.0f}%", "| 50% 이상", f"{np.mean(y10 >= .50) * 100:.0f}%", "| 30% 이상", f"{np.mean(y10 >= .30) * 100:.0f}%", "| 0% 미만", f"{np.mean(y10 < 0) * 100:.1f}%",
          "| 1년 +60% 이상", f"{np.mean(y1 >= .60) * 100:.0f}%")
