exec(open("/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/wf/boot.py").read().split("rep(\"v21 연구")[0])
for L in (20, 60, 250):
    P = paths(rw, L); y10 = P[:, -1] ** (1 / 10) - 1; y3 = P[:, 755] ** (1 / 3) - 1; y1 = P[:, 251] - 1
    print(f"덩어리 {L}일 | 10년 연45%↑ {np.mean(y10 >= .45) * 100:.0f}% | 3년 연45%↑ {np.mean(y3 >= .45) * 100:.0f}% | 1년 +45%↑ {np.mean(y1 >= .45) * 100:.0f}%")
