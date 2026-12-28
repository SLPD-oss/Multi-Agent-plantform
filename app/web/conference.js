// 会议室的外观与表演只读当前快照。没有实验写入、计时器或调度权限。
export const hairStyles = ['短发', '侧分', '长发', '丸子头', '寸头'];
export const palettes = [
  {
    key: 'hair',
    label: '发色',
    colors: ['#29283b', '#704330', '#d39144', '#b4b7cc', '#784d94', '#14586b'],
    names: ['墨黑', '栗棕', '蜜糖', '银灰', '葡萄', '靛青'],
  },
  {
    key: 'skin',
    label: '肤色',
    colors: ['#ffe3c8', '#ffca98', '#e6a16f', '#b9724d', '#804936'],
    names: ['浅杏', '蜜桃', '暖棕', '琥珀', '深棕'],
  },
  {
    key: 'shirt',
    label: '上衣',
    colors: ['#46c9af', '#6fa0fc', '#ff876a', '#f9ba4f', '#ae91f3', '#e3eaf7'],
    names: ['薄荷', '湖蓝', '珊瑚', '向日葵', '紫藤', '月白'],
  },
];

// 统一在 36 × 36 像素网格上绘制，屏幕和编辑器共享同一套图层。颜色只从固定选项中取。
export const ClientPortrait = {
  props: ['look', 'talking'],
  computed: {
    colors() {
      return Object.fromEntries(palettes.map((p) => ['--' + p.key, p.colors[this.look[p.key]]]));
    },
  },
  template: `
  <svg class="portrait" :style="colors" viewBox="0 0 36 36" shape-rendering="crispEdges" aria-hidden="true">
    <g fill="var(--hair)">
      <path v-if="look.style===2" d="M8 9H28V14H30V24H31V29H28V31H8V29H5V25H6V14H8Z"/>
      <path v-if="look.style===3" d="M14 0H22V1H24V3H25V7H22V9H14V7H11V3H12V1H14Z"/>
      <path v-if="look.style===3" fill="var(--shirt)" d="M13 5H23V7H13Z"/>
    </g>
    <path fill="#192336" d="M3 36V32H5V30H9V28H14V25H22V28H27V30H31V32H33V36Z"/>
    <path fill="var(--shirt)" d="M5 36V32H7V31H10V29H26V31H29V32H31V36Z"/>
    <path fill="#ffffff" opacity=".55" d="M6 32H12V33H6ZM24 32H30V33H24Z"/>
    <path fill="#22314b" d="M11 29H15V30H21V29H25V31H23V33H21V34H15V33H13V31H11Z"/>
    <path fill="var(--skin)" d="M15 24H21V31H19V32H17V31H15Z"/>
    <path fill="#6b352b" opacity=".55" d="M15 25H21V29H15Z"/>
    <path fill="#3f2930" d="M8 11H28V16H30V21H28V23H26V25H24V27H21V28H15V27H12V25H10V23H8V21H6V16H8Z"/>
    <path fill="var(--skin)" d="M9 10H27V17H29V20H26V23H25V24H23V26H20V27H16V26H13V24H11V23H10V20H7V17H9Z"/>
    <path opacity=".23" fill="#873f32" d="M10 12H26V15H24V14H13V15H11V21H10V19H8V18H10ZM24 22H26V23H24V25H22V26H20V27H16V26H14V25H20V24H23V23H24Z"/>
    <g fill="var(--hair)">
      <path v-if="look.style===4" d="M8 16V10H10V8H12V6H24V8H26V10H28V16H26V13H24V11H12V13H10V16Z"/>
      <template v-else>
        <path d="M7 16V10H8V8H10V6H12V5H15V4H22V5H25V6H27V8H29V17H26V14H24V11H13V13H11V15H10V18H8V16Z"/>
        <path v-if="look.style===0" d="M8 10V6H11V4H10V3H15V2H21V3H24V5H26V10H21V12H18V14H14V12H12V14H10V10Z"/>
        <path v-if="look.style===1" d="M8 8H11V5H14V3H23V5H25V8H22V10H20V12H18V13H14V14H10V13H8Z"/>
        <path v-if="look.style===2" d="M8 11H14V10H17V13H15V14H12V16H10V23H9V27H7V15H8ZM20 11H24V10H27V27H25V19H26V16H24V14H22V13H20Z"/>
        <path opacity=".19" fill="white" d="M10 9V7H13V6H19V7H15V8H12V9ZM22 7H25V8H22Z"/>
      </template>
    </g>
    <path fill="var(--hair)" d="M12 15H16V16H12ZM20 15H24V16H20Z"/>
    <g fill="#262035" class="eyes">
      <path d="M13 17H15V20H13ZM21 17H23V20H21Z"/>
      <path fill="white" d="M13 17H14V18H13ZM21 17H22V18H21Z"/>
    </g>
    <path v-if="look.glasses" fill="#212a3a" fill-rule="evenodd" d="M8 16H17V17H19V16H28V17H26V20H25V21H20V20H19V18H17V20H16V21H11V20H10V17H8ZM11 17V20H16V17ZM20 17V20H25V17Z"/>
    <path fill="#e5655e" opacity=".65" d="M11 21H14V22H11ZM22 21H25V22H22Z"/>
    <path fill="#713728" d="M16 22H17V23H20V22H21V23H20V24H17V23H16Z"/>
    <path v-if="talking" class="lip" fill="#673641" d="M16 22H21V24H20V25H17V24H16Z"/>
  </svg>`,
};

// 坐标与道具分开。近排椅背永远在人物前，转向电视不会搬动椅子。
// 每个座位的桌面物件相对本人定位，桌面、电脑屏和纸页都按会议桌的等距投影视角画。
const places = [
  [30.9, 64.3, 'book'],
  [47.1, 76.8, 'laptop'],
  [40.7, 57.8, 'book'],
  [56.9, 70.2, 'book'],
  [50.5, 51.2, 'laptop'],
  [66.7, 63.6, 'book'],
];

export function meetingPose(i, speaker, briefing, frame) {
  const [x, y, tool] = places[i],
    near = i % 2 === 1;
  const talk = i === speaker;
  const [sx, sy] = places[speaker] || [x, y];
  // 目光分拍切换，每隔几秒有人在听、有人低头。发言和交接只跟随可见的已提交记录。
  const phase = (Math.floor(frame / 10) + [2, 0, 5, 4, 3, 1][i]) % 7;
  let activity = tool === 'laptop' ? 'type' : phase < 3 ? 'write' : 'read';
  if (briefing && (frame < 50 || phase > 1)) activity = 'watch';
  else if (talk) activity = 'speak';
  else if (speaker >= 0 && (phase === 1 || phase >= 5)) activity = 'listen';
  const watch = activity === 'watch',
    listen = activity === 'listen';
  return {
    x,
    y: near ? y - 2 : y,
    tool,
    near,
    activity,
    sitting: true,
    talk,
    depth: near ? 600 : 400,
    right: watch || (listen ? sx > x : !near),
    rear: watch || (listen ? sy < y : near),
    // 桌面物品不能跟身体转向一起翻转。
    toolX: x + (near ? -3.8 : 2.85),
    toolY: y - (near ? 13.1 : 4.3),
  };
}

// 笔尖、手腕与袖口同组移动。袖口配色参照本地像素画，纯属画面细节。
export const DeskItem = {
  props: ['figure', 'index'],
  computed: {
    ink() {
      return ['#39384b', '#2e3342', '#4176ad', '#ffd33b', '#437b50', '#263a67'][this.index];
    },
  },
  template: `
    <svg class="desk-item" :class="[figure.activity,figure.tool]" viewBox="0 0 64 64"
        :style="{left:figure.toolX+'%',top:figure.toolY+'%','--sleeve':ink,'--lag':(-index*0.39)+'s'}"
        aria-hidden="true" shape-rendering="geometricPrecision">
      <g v-if="figure.tool==='laptop'">
        <path fill="#412732" opacity=".48" d="M4 33L35 17L59 29V33L28 49L4 37Z"/>
        <path fill="#273044" stroke="#20263a" stroke-width="2" d="M5 31L36 16L57 27V30L26 45L5 34Z"/>
        <path fill="#a7b7ce" d="M5 31L36 16L57 27L26 42Z"/>
        <g transform="matrix(1,-.49,1,.5,10,31)">
          <path fill="#273347" d="M0 0H26V11H0Z"/>
          <path stroke="#8195af" stroke-width=".8" d="M0 3H26M0 6H26M0 9H26M4 0V9M8 0V9M12 0V9M16 0V9M20 0V9M24 0V9"/>
          <path fill="#6e839f" d="M8 12H18V15H8Z"/>
        </g>
        <g v-if="figure.near" transform="matrix(1,-.49,0,1,5,31)">
          <rect x="-1" y="-23" width="33" height="24" rx="2" fill="#252c3b" stroke="#121927"/>
          <rect x="1" y="-21" width="29" height="20" fill="#245071"/>
          <path fill="#83e6c7" d="M3 -18H16V-16H3ZM3 -13H11V-12H3ZM3 -10H14V-9H3ZM3 -7H10V-6H3Z"/>
          <path fill="#ffcb80" class="bars" d="M17 -10H20V-4H17ZM21 -13H24V-4H21ZM25 -17H28V-4H25Z"/>
        </g>
        <g v-if="figure.activity==='type'" class="hands" :transform="figure.near?null:'rotate(180 31 30)'" fill="#ffcda0" stroke="#673e36" stroke-width="1.4">
          <g class="tap"><path d="M32 32l-4 -4 -6 1 -1 4 7 4z"/><path fill="var(--sleeve)" d="M27 37L32 31L48 38L58 57L51 61L41 45Z"/></g>
          <g class="tap"><path d="M46 26l-6 -5 -6 3 2 5 7 1z"/><path fill="var(--sleeve)" d="M42 30L46 24L61 32L70 51L64 55L55 39Z"/></g>
        </g>
        <g v-if="!figure.near" transform="matrix(1,-.49,0,1,26,43)">
          <rect x="-1" y="-22" width="33" height="23" rx="2" fill="#56667d" stroke="#1a243a" stroke-width="2"/>
          <path fill="#8596af" d="M0 -21H31V-19H0Z"/>
          <path fill="#adfde6" d="M13 -13H18V-8H13Z"/>
        </g>
      </g>
      <g v-else>
        <g v-if="figure.activity==='read'" class="reading">
          <path fill="var(--sleeve)" stroke="#312633" stroke-width="1.7" :d="figure.near?'M64 65L53 61L44 42L31 31L36 24L55 34Z':'M1 7L-2 19L13 31L21 22Z'"/>
          <g :transform="figure.near?'translate(6 -2)':'translate(58 -5) scale(-1 1)'">
            <path fill="#20354c" stroke="#172437" stroke-width="2" d="M4 9L21 3L23 5L41 11L45 36L25 31L23 30L8 37Z"/>
            <path fill="#ffedc9" d="M5 8L21 3L23 28L9 34Z"/>
            <path fill="#fffceb" d="M22 3L40 9L44 33L24 28Z"/>
            <path stroke="#66758d" stroke-width="1.35" d="M9 13L18 10M10 17L19 14M10 21L19 18M11 25L17 23M26 10L36 13M27 14L37 17M28 18L38 21M28 22L36 24"/>
            <path class="leaf" fill="#fff7dc" stroke="#ae926b" d="M22 3L31 -1L33 24L24 28Z"/>
            <path fill="#ffca96" stroke="#693d2d" stroke-width="1.6" d="M33 30L36 23L43 22L45 29L40 34Z"/>
          </g>
        </g>
        <g v-else :transform="figure.near?'translate(64 64) rotate(180)':null">
          <path fill="#442735" opacity=".5" d="M5 35L31 22L56 35V37L30 50L5 37Z"/>
          <g class="pages">
            <path fill="#24324a" stroke="#20243a" stroke-width="2" d="M6 32L31 19L55 32V35L30 48L6 35Z"/>
            <path fill="#d0b78e" d="M7 32L30 41L54 31V35L30 46L7 34Z"/>
            <path fill="#ffedbc" d="M6 32L30 19L41 24L17 37Z"/>
            <path fill="#fffbe7" d="M18 37L42 24L54 31L30 44Z"/>
            <path stroke="#ac8f6e" stroke-width="1.3" d="M17 37L42 24"/>
            <path stroke="#577088" stroke-width="1.25" d="M12 31L30 22M15 33L24 28.5M23 37L39 29M26 39L37 33.5M30 40L36 37"/>
            <path fill="#ff7c55" d="M41 25L44 23L44 28L40 29Z"/>
          </g>
          <path v-if="figure.activity==='write'" :d="figure.near?'M-5 -5L3 0L11 22L1 25L-7 6Z':'M1 6L12 7L10 22L-2 22Z'" fill="var(--sleeve)" stroke="#392f3b" stroke-width="1.4"/>
          <g v-if="figure.activity==='write'" class="pen">
            <path fill="var(--sleeve)" stroke="#392f3b" stroke-width="1.6" d="M-3 21L0 11L19 25L14 32L2 27Z"/>
            <path fill="#ffca96" stroke="#693d2d" stroke-width="1.6" d="M13 31L17 25L22 25L27 29L25 34L19 34Z"/>
            <g :transform="figure.near?'rotate(126 24 30)':null">
              <path stroke="#2f2934" stroke-width="4.8" d="M19 17L28 36"/>
              <path stroke="#ffb625" stroke-width="2.8" d="M19 17L27 33"/>
              <path stroke="#f47553" stroke-width="3" d="M18 15L20 19"/>
            </g>
          </g>
          <path v-else stroke="#984c27" stroke-width="3.5" d="M32 47L55 35"/>
          <path v-if="figure.activity!=='write'" stroke="#ffc954" stroke-width="1.8" d="M33 46L54 35"/>
        </g>
      </g>
    </svg>`,
};
