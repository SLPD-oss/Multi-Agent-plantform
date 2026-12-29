// 用同一组等距投影轴绘制休息间的地毯、沙发、茶几、咖啡机和书籍。
export function restFurniture() {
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
