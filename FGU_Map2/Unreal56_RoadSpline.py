import csv
import unreal

# 1. 指定 CSV 檔案絕對路徑
csv_path = r"C:\00Work\01Projects\GithubProjects\FGU_MR56\FGU_Map2\RoadSplinePoints.csv"

# 2. 讀取 CSV 並依照 SplineID 進行點位分組
splines_data = {}

with open(csv_path, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        s_id = int(row["SplineID"])
        if s_id not in splines_data:
            splines_data[s_id] = []

        pos = unreal.Vector(
            float(row["X"]), float(row["Y"]), float(row["Z"])
        )
        splines_data[s_id].append(pos)

# 3. 取得 Editor Subsystem 並清理舊的 Master Actor（避免重複生成）
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

for actor in actor_subsystem.get_all_level_actors():
    if actor.get_actor_label() == "OSM_Road_Network_Master":
        actor_subsystem.destroy_actor(actor)

# 4. 生成 Master Actor（使用 TargetPoint，原生自帶已註冊好的 RootComponent）
road_actor = actor_subsystem.spawn_actor_from_class(
    unreal.TargetPoint, unreal.Vector(0, 0, 0)
)
road_actor.set_actor_label("OSM_Road_Network_Master")
root_comp = road_actor.get_editor_property("root_component")

# 5. 依序生成 326 條道路分支 SplineComponent
created_count = 0

for s_id, points in splines_data.items():
    # 點位少於 2 個的無效線段直接跳過
    if len(points) < 2:
        continue

    comp_name = f"Road_Spline_{s_id}"
    spline_comp = unreal.new_object(
        unreal.SplineComponent, outer=road_actor, name=comp_name
    )

    # 將 SplineComponent 掛載至 RootComponent
    spline_comp.attach_to_component(
        root_comp,
        unreal.Name(),
        unreal.AttachmentRule.KEEP_RELATIVE,
        unreal.AttachmentRule.KEEP_RELATIVE,
        unreal.AttachmentRule.KEEP_RELATIVE,
        False,
    )

    # 寫入點位數據
    spline_comp.clear_spline_points()
    for pos in points:
        spline_comp.add_spline_point(
            pos, unreal.SplineCoordinateSpace.WORLD, update_spline=False
        )

    spline_comp.update_spline()
    created_count += 1

print(
    f"🎉 成功！已在 [OSM_Road_Network_Master] 下建立 {created_count} 條獨立道路 Splines！"
)