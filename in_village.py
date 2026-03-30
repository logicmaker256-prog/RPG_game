import os
import time
import random
import heapq
from IPython.display import clear_output

# ==========================================
# システム初期化 (Google Drive連携)
# ==========================================
def init_system():
    try:
        from google.colab import drive
        drive.mount('/content/drive')
        base_path = '/content/drive/MyDrive/my_status'
        print("Google Driveをマウントしました。")
    except:
        base_path = './my_status'
        print("※Colab環境外のため、ローカルフォルダを使用します。")

    if not os.path.exists(base_path):
        os.makedirs(base_path)

    print("--- セーブデータ確認 ---")
    slots = [f"キャラ{i}" for i in range(1, 6)]
    for slot in slots:
        slot_path = os.path.join(base_path, slot)
        if not os.path.exists(slot_path):
            os.makedirs(slot_path)
    return base_path

# ==========================================
# マップ・経路探索設定
# ==========================================
MAP_DATA = [
    list("○○○○○○○○○○○○○○○○"),
    list("○｜｜｜｜｜・・・・・・・・・○"),
    list("○｜｜｜｜｜・・・＊冒・・・・○"),
    list("○｜｜｜｜農・・・＊家食・・・○"),
    list("○｜｜｜｜｜・・ｘｘｘｘｘｘｘ○"),
    list("○・・・・・・・ｘ＊・・・・・○"),
    list("◎・・・・・井・教＊・・・・・○"),
    list("◎・・・・・・・・＊・・・・・○"),
    list("◎・・・・・・・自＊・・・・・○"),
    list("◎Ｇ・・・・・・家＊・・・・・○"),
    list("○・・・・・・・ア＊・・・・・○"),
    list("○・・・・・・・・＊・・・・・○"),
    list("○・・・・・・・ど＊・・・・・○"),
    list("○・・・・・・・・・・・・・・○"),
    list("○・・・・・・・・・・・・・・○"),
    list("○○○○○○○○○○○○○○○○")
]

WALKABLE = ["・", "ｘ", "◎", "自", "ア", "教", "食", "冒", "井"]
UNWALKABLE = ["○", "｜", "＊", "家", "ど", "農", "害", "Ｇ"]

def get_mark_positions(mark):
    positions = []
    for r in range(16):
        for c in range(16):
            if MAP_DATA[r][c] == mark:
                positions.append((r, c))
    return positions

def get_adjacent_walkable(r, c):
    """対象マスの隣接する歩行可能なマスを返す"""
    adj = []
    for dr, dc in [(-1,0), (1,0), (0,-1), (0,1)]:
        nr, nc = r + dr, c + dc
        if 0 <= nr < 16 and 0 <= nc < 16 and MAP_DATA[nr][nc] in WALKABLE:
            adj.append((nr, nc))
    return adj

def heuristic(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

def a_star_search(start, goal_mark):
    """A*アルゴリズムによる経路探索"""
    goals = get_mark_positions(goal_mark)
    if not goals: return []
    
    # 目的地が歩けないマスの場合は、隣接マスをゴールとする
    valid_goals = []
    for g in goals:
        if MAP_DATA[g[0]][g[1]] in UNWALKABLE:
            valid_goals.extend(get_adjacent_walkable(g[0], g[1]))
        else:
            valid_goals.append(g)
            
    if not valid_goals: return []

    frontier = []
    heapq.heappush(frontier, (0, start))
    came_from = {start: None}
    cost_so_far = {start: 0}

    while frontier:
        _, current = heapq.heappop(frontier)

        if current in valid_goals:
            path = []
            while current != start:
                path.append(current)
                current = came_from[current]
            path.reverse()
            return path

        for dr, dc in [(-1,0), (1,0), (0,-1), (0,1)]:
            nr, nc = current[0] + dr, current[1] + dc
            if 0 <= nr < 16 and 0 <= nc < 16 and MAP_DATA[nr][nc] in WALKABLE:
                next_node = (nr, nc)
                new_cost = cost_so_far[current] + 1
                if next_node not in cost_so_far or new_cost < cost_so_far[next_node]:
                    cost_so_far[next_node] = new_cost
                    priority = new_cost + min(heuristic(next_node, g) for g in valid_goals)
                    heapq.heappush(frontier, (priority, next_node))
                    came_from[next_node] = current
    return []

# ==========================================
# キャラクタ・ゲームエンジン
# ==========================================
class Character:
    def __init__(self, save_path):
        self.save_path = save_path
        self.name = ""
        self.base_stats = {"体力": 0, "攻撃力": 0, "防御力": 0, "知力": 0, "素早さ": 0}
        self.stats = {}
        self.personality = ""
        self.hp = 0
        self.max_hp = 0
        self.exp = 0
        self.level = 1
        self.gold = 100
        self.fullness = 100
        self.sleepiness = 100
        self.inventory = []
        self.equipment = None
        self.pos = get_mark_positions("自")[0] if get_mark_positions("自") else (8, 8)
        self.kami_point = 0
        self.move_cost_accum = 0
        self.policy = "通常"

    def make_character(self):
        print("\n--- キャラメイク ---")
        self.name = input("名前を入力してください: ")
        print(f"5ポイントをステータスに振り分けてください。")
        
        points_left = 5
        for stat in ["体力", "攻撃力", "防御力", "知力", "素早さ"]:
            if points_left == 0:
                break
            while True:
                try:
                    val = int(input(f"{stat} (残り{points_left}ポイント): "))
                    if 0 <= val <= points_left:
                        self.base_stats[stat] = val
                        points_left -= val
                        break
                    else:
                        print("無効な数値です。")
                except ValueError:
                    print("数値を入力してください。")
        
        self._determine_personality()
        self.full_recovery()

    def _determine_personality(self):
        self.stats = self.base_stats.copy()
        max_val = max(self.base_stats.values())
        
        # 性格判定ロジック
        if self.base_stats["体力"] == max_val:
            self.personality = "体力バカ"
            self.stats["体力"] += 3
        elif self.base_stats["攻撃力"] == max_val:
            self.personality = "勇敢"
            self.stats["攻撃力"] += 3
        elif self.base_stats["防御力"] == max_val:
            self.personality = "臆病"
            self.stats["防御力"] += 3
        elif self.base_stats["知力"] == max_val:
            self.personality = "内向的"
            self.stats["知力"] += 3
        elif self.base_stats["素早さ"] == max_val:
            self.personality = "収集癖"
            self.stats["素早さ"] += 3
            
        self.max_hp = self.stats["体力"] * 10
        if self.max_hp == 0: self.max_hp = 10 # 最低保証

    def full_recovery(self):
        self.hp = self.max_hp
        self.fullness = 100
        self.sleepiness = 100

    def get_inner_voice(self):
        voices = {
            "体力バカ": "「筋肉があれば何とかなる！」",
            "勇敢": "「モンスタを倒せ！」",
            "臆病": "「敵が強そうだから逃げよう…」",
            "内向的": "「天気も良いし本でも読むかな」",
            "収集癖": "「キラキラ光るものを見つけた」"
        }
        return voices.get(self.personality, "「よし、頑張ろう」")

class GameEngine:
    def __init__(self, chara):
        self.chara = chara
        self.time_min = 6 * 60 # 朝6時スタート
        self.state = "自宅"
        self.current_quest = None
        self.path = []
        self.system_msg = "ゲーム開始"
        self.is_debug_finished = False

    def get_time_str(self):
        h = (self.time_min // 60) % 24
        m = self.time_min % 60
        return f"{h:02}:{m:02}"

    def is_daytime(self):
        h = (self.time_min // 60) % 24
        return 6 <= h < 18

    def advance_time(self, minutes):
        self.time_min += minutes
        # 12分(1マス移動)で満腹度・睡眠が1減少
        decrease = minutes / 12.0
        self.chara.fullness = max(0, int(self.chara.fullness - decrease))
        self.chara.sleepiness = max(0, int(self.chara.sleepiness - decrease))

    def render(self):
        clear_output(wait=True)
        # 画面構築
        c = self.chara
        print(f"時刻: {self.get_time_str()} | {c.name} (Lv{c.level}) | 性格: {c.personality}")
        print(f"HP: {c.hp}/{c.max_hp}｜EXP: {c.exp} | 神P: {c.kami_point}")
        print(f"満腹度: {c.fullness:3} ｜睡眠: {c.sleepiness:3} ｜G: {c.gold}")
        print(f"行動方針: {c.policy} | 行動状態: {self.state}")
        print(f"心の声: {c.get_inner_voice()}")
        print(f"システム: {self.system_msg}")
        print("-" * 30)
        
        # マップ描画
        for r in range(16):
            row_str = ""
            for col in range(16):
                if (r, col) == c.pos:
                    row_str += "▲" # 北向き固定(簡略化)
                else:
                    row_str += MAP_DATA[r][col]
            print(row_str)
            
        print("-" * 30)
        equip_str = c.equipment if c.equipment else "なし"
        inv_str = "/".join(c.inventory) if c.inventory else "空"
        print(f"装備: {equip_str}")
        print(f"インベントリ: {inv_str} ({len(c.inventory)}/20)")

    def apply_kami_point(self):
        while self.chara.kami_point > 0:
            print("\n--- 神ポイント使用 (現在: {}P) ---".format(self.chara.kami_point))
            print("1. アイテム創造 (10P)")
            print("2. 強制命令 (5P)")
            print("3. 指示 (2P)")
            print("4. 使用しない")
            ans = input("選択してください: ")
            if ans == '1' and self.chara.kami_point >= 10:
                if len(self.chara.inventory) < 20:
                    items = ["剣", "鎧", "盾", "弓"]
                    bless = random.randint(1, 3)
                    new_item = f"{random.choice(items)}+{bless}"
                    self.chara.inventory.append(new_item)
                    self.chara.kami_point -= 10
                    print(f"{new_item}を創造しました！")
                else:
                    print("インベントリが一杯です。")
            elif ans == '2' and self.chara.kami_point >= 5:
                cmd = input("命令 (1:ガンガン行こう 2:命大事に 3:探索重視 4:帰ろう): ")
                policies = {'1':"ガンガン行こう", '2':"命大事に", '3':"探索重視", '4':"帰ろう"}
                if cmd in policies:
                    self.chara.policy = policies[cmd]
                    self.chara.kami_point -= 5
            elif ans == '3' and self.chara.kami_point >= 2:
                cmd = input("指示 (1:ガンガン行こう 2:命大事に 3:探索重視 4:帰ろう): ")
                policies = {'1':"ガンガン行こう", '2':"命大事に", '3':"探索重視", '4':"帰ろう"}
                if cmd in policies and random.random() > 0.3: # 70%で言うことを聞く
                    self.chara.policy = policies[cmd]
                    self.chara.kami_point -= 2
            elif ans == '4':
                break
            else:
                print("ポイントが足りないか、無効な入力です。")

    def step(self):
        # 欲求・死亡判定
        if self.chara.fullness <= 0:
            self.system_msg = "餓死しました..."
            self.is_debug_finished = True
            return

        # 探索行動 (昼20%、探索重視なら+10%)
        explore_prob = 0.3 if self.chara.policy == "探索重視" else 0.2
        if self.chara.policy == "収集癖": explore_prob += 0.2
        
        if self.is_daytime() and random.random() < explore_prob and not self.path:
            self.system_msg = "周囲を探索中..."
            self.advance_time(60) # 1時間消費
            if random.random() < (0.5 if self.chara.personality == "収集癖" else 0.3):
                self.chara.gold += 10
                self.system_msg = "探索成功！ 10Gを見つけた！"
            return

        # 移動処理
        if self.path:
            next_pos = self.path.pop(0)
            self.chara.pos = next_pos
            self.advance_time(12) # 1マス12分
            self.chara.move_cost_accum += 1
            if self.chara.move_cost_accum >= 3:
                self.chara.move_cost_accum -= 3
                self.chara.kami_point = min(10, self.chara.kami_point + 1)
            return

        # ステートマシン (状態に応じた次の行動決定)
        if self.state == "自宅":
            self.chara.full_recovery()
            self.system_msg = "朝だ！食堂へ向かおう。"
            self.path = a_star_search(self.chara.pos, "食")
            self.state = "食堂へ移動(朝)"
            
        elif self.state == "食堂へ移動(朝)":
            self.chara.gold -= 10
            self.chara.fullness = 100
            self.system_msg = "朝食を食べた(10G)。ギルドへ向かう。"
            self.path = a_star_search(self.chara.pos, "冒")
            self.state = "ギルドへ移動"

        elif self.state == "ギルドへ移動":
            # 依頼受注
            quests = [
                {"name": "ドブ掃除", "target": "ど", "time": 180, "gold": 20, "exp": 10, "req_lv": 1},
                {"name": "農家の手伝い", "target": "農", "time": 360, "gold": 50, "exp": 10, "req_lv": 1}
            ]
            if self.chara.level >= 2:
                quests.append({"name": "門の確認", "target": "◎", "time": 120, "gold": 20, "exp": 10, "req_lv": 2})

            available = [q for q in quests if q["req_lv"] <= self.chara.level]
            self.current_quest = random.choice(available)
            self.system_msg = f"依頼『{self.current_quest['name']}』を受注！アイテム屋へ。"
            self.path = a_star_search(self.chara.pos, "ア")
            self.state = "アイテム屋へ移動"

        elif self.state == "アイテム屋へ移動":
            # 食料購入
            while self.chara.gold >= 30 and self.chara.inventory.count("食料") < 3 and len(self.chara.inventory) < 20:
                self.chara.gold -= 30
                self.chara.inventory.append("食料")
            self.system_msg = f"食料を補充。{self.current_quest['name']}へ向かう！"
            self.path = a_star_search(self.chara.pos, self.current_quest["target"])
            self.state = "仕事場へ移動"

        elif self.state == "仕事場へ移動":
            self.system_msg = f"仕事中...（{self.current_quest['time']}分）"
            self.advance_time(self.current_quest['time'])
            
            # 仕事中の食事処理
            if self.chara.fullness < 50 and "食料" in self.chara.inventory:
                self.chara.inventory.remove("食料")
                self.chara.fullness = 100
                
            self.state = "仕事完了"

        elif self.state == "仕事完了":
            # デバッグ終了条件判定
            if self.current_quest["name"] == "門の確認":
                self.system_msg = "門の確認が完了しました！デバッグ終了条件を満たしました。"
                self.is_debug_finished = True
                return

            self.system_msg = "仕事完了！ギルドへ報告に行く。"
            self.path = a_star_search(self.chara.pos, "冒")
            self.state = "ギルドへ報告"

        elif self.state == "ギルドへ報告":
            self.chara.gold += self.current_quest["gold"]
            self.chara.exp += self.current_quest["exp"]
            self.system_msg = f"報酬{self.current_quest['gold']}GとEXP{self.current_quest['exp']}を獲得！食堂へ。"
            
            # レベルアップ判定
            if self.chara.exp >= self.chara.level * 100:
                self.chara.level += 1
                self.chara.exp = 0
                self.system_msg += f" レベルアップ(Lv{self.chara.level})！"

            self.path = a_star_search(self.chara.pos, "食")
            self.state = "食堂へ移動(夜)"

        elif self.state == "食堂へ移動(夜)":
            if self.chara.gold >= 10:
                self.chara.gold -= 10
                self.chara.fullness = 100
                self.system_msg = "夕食を食べた。家に帰って寝よう。"
            else:
                self.system_msg = "お金がなくて夕食が食べられない...家に帰ろう。"
            self.path = a_star_search(self.chara.pos, "自")
            self.state = "自宅へ移動"

        elif self.state == "自宅へ移動":
            self.system_msg = "Zzz..."
            self.state = "睡眠中"
            self.render()
            # 睡眠時に神ポイント介入
            if self.chara.kami_point > 0:
                self.apply_kami_point()
            
            self.time_min = 6 * 60 # 翌朝6時
            self.state = "自宅"

# ==========================================
# メイン実行ブロック
# ==========================================
def main():
    base_path = init_system()
    slot_path = os.path.join(base_path, "キャラ1") # 簡略化のためスロット1固定
    
    player = Character(slot_path)
    player.make_character()
    
    engine = GameEngine(player)
    
    print("シミュレーションを開始します...")
    time.sleep(2)
    
    while not engine.is_debug_finished:
        engine.render()
        engine.step()
        time.sleep(0.5) # 描画速度調整 (速くしたい場合は0.1等に変更)

    engine.render()
    print("\n=== テストプレイ終了 ===")

if __name__ == "__main__":
    main()
