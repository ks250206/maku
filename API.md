# 公開 API

`python tools/quality.py --update` で生成します。変更時は差分と互換性を確認してください。

## maku

~~~shiki
pub async fn background(ui: async fn(Channel[Progress]) -> Result[Unit, String] effects { Async | e }, worker: async fn(Channel[Progress]) -> Result[Unit, String] effects { Async | e }) -> Result[Bool, String] effects { Async | e }
pub async fn files(dir: String) -> Result[Array[String], String] effects { Async, FileSystem }
pub async fn notify(events: Channel[Progress], value: Progress) -> Result[Unit, String] effects { Async }
pub async fn picker(dir: String) -> Result[Picker, String] effects { Async, FileSystem }
pub async fn run(initial: Model, interactive: Bool) -> Result[Unit, String] effects { Async, Console }
pub async fn run_effects[T](initial: T, interactive: Bool, step: fn(T, Event) -> (T, Array[Command]), render: fn(T) -> Frame, execute: async fn(String) -> Result[Event, String] effects { Async | e }) -> Result[Unit, String] effects { Async, Console | e }
pub async fn run_plain[T, R: Reader, W: Writer](initial: T, reader: R, writer: W, step: fn(T, Event) -> (T, Array[Command]), render: fn(T) -> Frame) -> Result[T, String] effects { Async }
pub async fn run_with[T](initial: T, interactive: Bool, step: fn(T, Event) -> (T, Array[Command]), render: fn(T) -> Frame) -> Result[Unit, String] effects { Async, Console }
pub enum Command { Exit, Redraw, Request(String) }
pub enum Event { Key(String), Paste(String), Mouse(Int, Int, Int), Resize(Int, Int), Tick, Quit }
pub enum Route { Push(String), Modal(String), Back }
pub fn activate(ev: Event, area: Rect, focused: Bool) -> Bool
pub fn ansi(old: Option[Frame], f: Frame, color: Bool) -> String
pub fn apply(base: Frame, ops: Array[DrawOp]) -> Frame
pub fn binding(key: String, bindings: Array[(String, String)]) -> String
pub fn border(f: Frame, area: Rect, style: Style) -> Frame
pub fn button(f: Frame, r: Rect, s: String, focused: Bool, t: Theme) -> Frame
pub fn chart(f: Frame, area: Rect, data: Array[F64], t: Theme) -> Frame
pub fn checkbox(f: Frame, r: Rect, s: String, checked: Bool, focused: Bool, t: Theme) -> Frame
pub fn choose(current: Int, n: Int, ev: Event) -> Int
pub fn context[T](operation: String, result: Result[T, String]) -> Result[T, Failure]
pub fn dialog(f: Frame, r: Rect, title: String, lines: Array[String], t: Theme) -> Frame
pub fn diff(old: Option[Frame], f: Frame) -> Array[DrawOp]
pub fn edit(e: Editor, ev: Event) -> Editor
pub fn editor(value: String, multiline: Bool) -> Editor
pub fn flex(r: Rect, items: Array[Flex], gap: Int, vertical: Bool) -> Result[Array[Rect], String]
pub fn focus(current: Int, areas: Array[Rect], ev: Event) -> Int
pub fn frame(w: Int, h: Int) -> Frame
pub fn grid(r: Rect, columns: Array[Int], rows: Array[Int]) -> Array[Rect]
pub fn highlight(f: Frame, area: Rect, line: String, theme: Theme) -> Frame
pub fn hit(r: Rect, x: Int, y: Int) -> Bool
pub fn input(f: Frame, r: Rect, e: Editor, focused: Bool, theme: Theme) -> Frame
pub fn label(f: Frame, r: Rect, s: String, style: Style) -> Frame
pub fn list_view(f: Frame, r: Rect, items: Array[String], selected: Int) -> Frame
pub fn log_view(f: Frame, r: Rect, lines: Array[String], offset: Int, t: Theme) -> Frame
pub fn markdown(f: Frame, area: Rect, source: String, scroll: Int, theme: Theme) -> Result[Frame, String]
pub fn memory(initial: Model, events: Array[Event]) -> Memory[Model]
pub fn memory_effects[T](initial: T, events: Array[Event], step: fn(T, Event) -> (T, Array[Command]), render: fn(T) -> Frame, execute: fn(String) -> Option[Event]) -> Memory[T]
pub fn memory_with[T](initial: T, events: Array[Event], step: fn(T, Event) -> (T, Array[Command]), render: fn(T) -> Frame) -> Memory[T]
pub fn navigate(nav: Navigation, action: Route) -> Navigation
pub fn parse_event(line: String) -> Event
pub fn pick(p: Picker, ev: Event) -> (Picker, Option[String])
pub fn plain(f: Frame) -> String
pub fn progress(f: Frame, r: Rect, ratio: F64, t: Theme) -> Frame
pub fn query_rows(rows: Array[Array[String]], search: String, column: Int, descending: Bool, keep: fn(Array[String]) -> Bool) -> Array[Int]
pub fn radios(f: Frame, r: Rect, items: Array[String], selected: Int, t: Theme) -> Frame
pub fn remap(ev: Event, keys: Array[(String, String)]) -> Event
pub fn rgb(red: Int, green: Int, blue: Int) -> Result[Int, String]
pub fn scrollbar(f: Frame, r: Rect, offset: Int, total: Int, t: Theme) -> Frame
pub fn select(f: Frame, r: Rect, options: Array[String], selected: Int, expanded: Bool, t: Theme) -> Frame
pub fn select_focused(f: Frame, r: Rect, options: Array[String], selected: Int, expanded: Bool, focused: Bool, t: Theme) -> Frame
pub fn sparkline(f: Frame, r: Rect, xs: Array[F64], t: Theme) -> Frame
pub fn spinner(f: Frame, r: Rect, tick: Int, t: Theme) -> Frame
pub fn split(r: Rect, tracks: Array[Int], vertical: Bool) -> Array[Rect]
pub fn table(f: Frame, r: Rect, rows: Array[Array[String]], selected: Int) -> Frame
pub fn tabs(f: Frame, r: Rect, items: Array[String], selected: Int, t: Theme) -> Frame
pub fn toggle_branch(open: Array[Array[Int]], row: TreeRow) -> Array[Array[Int]]
pub fn tree(f: Frame, r: Rect, rows: Array[TreeRow], selected: Int) -> Frame
pub fn tree_rows(nodes: Array[TreeNode], open: Array[Array[Int]]) -> Array[TreeRow]
pub fn update(m: Model, ev: Event) -> (Model, Array[Command])
pub fn validate_field(value: String, rule: Rule) -> Result[Unit, String]
pub fn view(m: Model) -> Frame
pub fn virtual_table(f: Frame, area: Rect, count: Int, first: Int, selected: Int, row_at: fn(Int) -> Array[String]) -> Frame
pub fn write_with(f: Frame, r: Rect, s: String, style: Style, measure: fn(String) -> Int) -> Frame
pub struct Cell { pub glyph: String, pub width: Int, pub style: Style }
pub struct DrawOp { pub x: Int, pub y: Int, pub cells: Array[Cell] }
pub struct Editor { pub value: String, pub cursor: Int, pub multiline: Bool }
pub struct Failure { pub library: String, pub operation: String, pub detail: String }
pub struct Flex { pub basis: Int = 0, pub grow: Int = 1 }
pub struct Frame { pub w: Int, pub h: Int, pub cells: Array[Cell] }
pub struct Memory[T] { pub model: T, pub frames: Array[Frame], pub changes: Array[Array[DrawOp]] }
pub struct Model { pub rows: Array[Array[String]], pub selected: Int = 0, pub w: Int, pub h: Int }
pub struct Navigation { pub pages: Array[String], pub modals: Array[String] = [] }
pub struct Picker { pub entries: Array[String], pub selected: Int }
pub struct Progress { pub done: Int, pub total: Int, pub message: String }
pub struct Rect { pub x: Int = 0, pub y: Int = 0, pub w: Int, pub h: Int }
pub struct Rule { pub required: Bool = false, pub maximum: Int = 0, pub numeric: Bool = false }
pub struct Style { pub fg: Int = -1, pub bg: Int = -1, pub bold: Bool = false }
pub struct Theme { pub normal: Style = Style.default(), pub active: Style = Style { fg: 0, bg: 6, bold: true }, pub muted: Style = Style { fg: 8, .. }, pub accent: Style = Style { fg: 6, bold: true, .. }, }
pub struct TreeNode { pub name: String, pub children: Array[TreeNode] = [] }
pub struct TreeRow { pub label: String, pub path: Array[Int], pub branch: Bool }
~~~
