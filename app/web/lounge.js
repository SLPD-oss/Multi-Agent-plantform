// 用同一组等距投影轴绘制休息间的地毯、沙发、茶几、咖啡机和书籍。
export function restFurniture(zone = 'lounge') {
  const parts = [],
    source = (x, y, a, b, z = 0) => [x + a - b, y + 0.445 * a + 0.505 * b - z];
  const poly = (pts, c, s = '#3e3745', w = 1.5) =>
    parts.push(
      '<polygon points="' +
        pts.map((v) => v.join(',')).join(' ') +
        '" fill="' +
        c +
        '" stroke="' +
        s +
        '" stroke-width="' +
        w +
        '" stroke-linejoin="round"/>',
    );
  const floor = (x, y, w, d, c, edge, sw = 1) =>
    poly([[x, y], source(x, y, w, 0), source(x, y, w, d), source(x, y, 0, d)], c, edge, sw);
  const oak = ['#efbd89', '#ae6746', '#874936'],
    wood = ['#956146', '#744735', '#462f36'],
    teal = ['#93c8ba', '#4f988d', '#376c6b'],
    dark = ['#51908c', '#336662', '#24454f'],
    yellow = ['#ffcf7f', '#d89252', '#b76b49'],
    white = ['#fff8df', '#ead6ac', '#c6bba5'],
    navy = ['#546079', '#374458', '#243347'];
  function cube(x, y, w, d, h, z, p, b = '#352e40', line = 1.4) {
    const pt = (u, v, t = 0) => source(x, y, u, v, z + t);
    poly([pt(0, d, h), pt(w, d, h), pt(w, d), pt(0, d)], p[1], b, line);
    poly([pt(w, d, h), pt(w, 0, h), pt(w, 0), pt(w, d)], p[2], b, line);
    poly([pt(0, 0, h), pt(w, 0, h), pt(w, d, h), pt(0, d, h)], p[0], b, line);
  }
  const oval = (x, y, w, h, c) =>
    parts.push(
      '<ellipse cx="' + x + '" cy="' + y + '" rx="' + w + '" ry="' + h + '" fill="' + c + '"/>',
    );
  function mug(x, y, shade) {
    oval(x, y, 9, 3, '#3e213b44');
    parts.push(
      '<path d="M' +
        (x + 4) +
        ' ' +
        (y - 10) +
        ' q11 -3 4 7 l-4 1 M' +
        (x - 6) +
        ' ' +
        (y - 11) +
        ' l1 10 q5 5 10 0 l1 -10z" fill="' +
        shade +
        '" stroke="#593e3c" stroke-width="1.5"/>',
    );
    oval(x, y - 11, 6, 3, shade);
    oval(x, y - 11, 4.8, 2, '#533128');
  }
  // 办公室墙体复用既有素材。行政区的文件柜、名册、接待桌都按同一投影绘制。
  if (zone !== 'lounge') {
    const hr = zone === 'hr',
      paint = hr ? teal : yellow;
    floor(494, 377, 225, 185, '#36293666', 'none');
    floor(494, 371, 225, 185, hr ? '#41727a' : '#9a614e', '#4b3342', 3);
    floor(494, 380, 206, 167, hr ? '#9cd4c3' : '#fac780', '#fbe7ac', 2);
    floor(494, 386, 195, 156, hr ? '#529695' : '#c88267', '#573f49', 1);
    for (let j = 0; j < 6; j++) {
      const pos = source(494, 400, j * 29, 14);
      floor(...pos, 12, 116, hr ? '#60a8a1' : '#dd9976', 'none');
    }
    // 靠墙的分格档案柜和花色书脊。
    for (let n = 0; n < 3; n++) {
      let x = 380 + n * 48,
        y = 245 + n * 21;
      cube(x, y, 47, 30, 49, 0, wood);
      for (let i = 0; i < 3; i++) {
        cube(...source(x, y, 2, 29), 42, 3, 14, 1 + i * 16, oak);
        cube(...source(x, y, 16, 32), 13, 2, 4, 7 + i * 16, white);
      }
      cube(x - 1, y - 3, 50, 33, 4, 49, oak);
      if (n !== 1)
        for (let i = 0; i < 5; i++)
          cube(
            ...source(x, y, 5 + i * 6, 7),
            6,
            14,
            13 + (i % 3) * 3,
            53,
            [navy, paint, white, dark, wood][i],
          );
    }
    // 靠前的木质桌，右侧摆放待交接资料、签收单与笔筒。
    cube(353, 390, 94, 61, 30, 3, wood);
    cube(351, 386, 102, 67, 7, 33, oak);
    cube(380, 403, 40, 27, 3, 40, white);
    for (let i = 0; i < 4; i++) floor(375 - i * 4, 402 + i * 2, 28, 1, '#8f827b', 'none', 0);
    mug(331, 396, '#f0e3cc');
    if (hr) {
      for (let i = 0; i < 4; i++) cube(420, 421, 23, 30, 4, 40 + i * 4, [teal, white, yellow, white][i]);
      cube(343, 409, 14, 14, 16, 40, navy);
    } else {
      cube(411, 431, 30, 22, 3, 40, navy);
      cube(441, 442, 4, 22, 20, 43, navy);
    }
    for (let n = 0; n < 3; n++) {
      let x = 218 + n * 53,
        y = 441 + n * 24;
      cube(x, y, 43, 41, 14, 2, wood);
      cube(x, y, 45, 42, 9, 16, paint);
      cube(x, y, 44, 7, 30, 19, paint);
    }
    cube(795, 414, 58, 26, 42, 1, wood);
    cube(791, 410, 64, 31, 6, 43, oak);
    mug(803, 379, '#f0cd84');
    mug(817, 385, '#a7d3ed');
    return '<svg viewBox="0 0 1000 747" aria-hidden="true">' + parts.join('') + '</svg>';
  }
  // 编织地毯及条纹包边
  floor(324, 365, 229, 180, '#a46143', '#7c4942', 3);
  floor(324, 370, 218, 169, '#edb775', '#fce2a7', 3);
  floor(324, 376, 205, 156, '#b86047', '#9a4e41', 2);
  floor(324, 381, 194, 145, '#d38661', '#ffd3a3', 3);
  for (let i = 0; i < 10; i++)
    for (let j = 0; j < 7; j++) {
      const [x, y] = source(324, 386, i * 19 + 3, j * 20 + 1);
      floor(x, y, 9, 9, '#edb38766', '#9e483300');
    }
  // 低靠背沙发，使用分离的坐垫、脚垫和扶手
  floor(276, 338, 88, 156, '#43294340', 'none');
  cube(276, 337, 79, 150, 15, 6, dark);
  for (let i = 0; i < 3; i++) {
    const pos = (x, y) => source(276, 337, x, y + i * 43 + 10);
    cube(...pos(0, 0), 18, 43, 54, 20, teal);
    cube(...pos(16, 0), 63, 43, 11, 21, teal);
    cube(...pos(14, 2), 12, 39, 30, 32, ['#b1d9bd', '#83bda5', '#57978e'], '#3d6961', 1.2);
  }
  cube(276, 337, 79, 11, 38, 9, dark);
  cube(...source(276, 337, 33, 20), 17, 25, 20, 32, yellow);
  cube(...source(276, 337, 26, 103), 21, 18, 24, 32, white);
  cube(...source(276, 337, 0, 138), 79, 12, 38, 9, dark);
  // 茶几下层、四条腿、书和饮料
  floor(367, 425, 59, 89, '#4d263c4a', 'none');
  for (const [a, b] of [
    [3, 3],
    [3, 76],
    [45, 3],
    [45, 76],
  ])
    cube(...source(367, 425, a, b), 7, 7, 26, 0, wood);
  cube(367, 425, 55, 86, 5, 8, wood);
  cube(365, 422, 62, 92, 6, 24, oak);
  cube(336, 424, 24, 17, 4, 0, navy);
  cube(334, 419, 23, 16, 4, 0, white);
  cube(336, 415, 24, 16, 2, 0, teal);
  mug(382, 417, '#f9d485');
  mug(354, 449, '#fff6db');
  // 窗边矮凳和可移动脚凳
  function pouf(x, y, p) {
    floor(x + 1, y + 3, 41, 42, '#45313d44', 'none');
    cube(x, y, 38, 38, 18, 3, p);
    cube(x, y, 40, 40, 10, 21, p);
  }
  pouf(446, 493, yellow);
  pouf(615, 502, teal);
  // 胡桃木书架及书脊
  const ox = 692,
    oy = 498;
  floor(ox, oy + 4, 93, 29, '#31162644', 'none');
  cube(ox, oy, 88, 28, 54, 0, wood);
  for (let r = 0; r < 2; r++) {
    let i = 0;
    while (i < 79) {
      const k = Math.floor(i / 8),
        w = [6, 9, 8, 7][(k + r) % 4];
      cube(
        ...source(ox, oy, 3 + i, 15),
        w,
        14,
        14 + ((k * 17 + r * 7) % 8),
        5 + r * 24,
        [teal, yellow, white, navy][(r + k + Math.floor(i / 6)) % 4],
        '#573c43',
        0.85,
      );
      i += w + 1;
    }
    cube(ox, oy, 89, 30, 4, 25 + r * 26, oak);
  }
  cube(688, 495, 96, 34, 4, 54, oak);
  // 墙边咖啡机、杯子
  cube(775, 357, 30, 25, 37, 0, navy);
  cube(752, 369, 28, 9, 3, 4, navy);
  cube(752, 369, 28, 9, 11, 24, navy);
  mug(762, 367, '#f3ebe1');
  mug(797, 369, '#84d9cf');
  mug(814, 377, '#ffdc95');
  return '<svg viewBox="0 0 1000 747" aria-hidden="true">' + parts.join('') + '</svg>';
}
