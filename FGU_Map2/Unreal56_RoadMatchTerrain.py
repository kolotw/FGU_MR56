import csv
import unreal

# 1. 檔案路徑設定
csv_path = r"C:\00Work\01Projects\GithubProjects\FGU_MR56\FGU_Map2\RoadSplinePoints.csv"

actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
editor_subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

world = editor_subsystem.get_editor_world()

splines_data = {}
with open(csv_path, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        s_id = int(row["SplineID"])
        if s_id not in splines_data:
            splines_data[s_id] = []
        splines_data[s_id].append(unreal.Vector(float(row["X"]), float(row["Y"]), float(row["Z"])))

for actor in actor_subsystem.get_all_level_actors():
    label = actor.get_actor_label()
    if label and (label.startswith("OSM_Road_") or label == "OSM_Road_Network_Master"):
        actor_subsystem.destroy_actor(actor)

hit_count = 0
miss_count = 0

def get_terrain_z(world_obj, x, y, default_z):
    global hit_count, miss_count
    start = unreal.Vector(x, y, 1000000.0)
    end = unreal.Vector(x, y, -1000000.0)
    
    try:
        # 【變更核心】改用球體射線 (Sphere Trace)，給予半徑 100.0 的物理體積
        trace_result = unreal.SystemLibrary.sphere_trace_single_for_objects(
            world_obj, 
            start, 
            end,
            100.0, # 球體半徑，確保不會從多邊形縫隙漏掉
            [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1], # 對應 WorldStatic
            False, 
            [], 
            unreal.DrawDebugTrace.NONE, 
            True
        )
        
        is_hit = trace_result[0] if isinstance(trace_result, tuple) else getattr(trace_result, "blocking_hit", False)
        hit_obj = trace_result[1] if isinstance(trace_result, tuple) else trace_result

        if is_hit and hit_obj:
            impact_pt = getattr(hit_obj, "impact_point", None)
            if impact_pt:
                hit_count += 1
                return impact_pt.z + 15.0 
    except Exception:
        pass
    
    miss_count += 1
    return default_z

unreal.log("開始生成原生 Spline 道路 (使用球體射線)...")
created_count = 0

with unreal.ScopedEditorTransaction("Spawn OSM Roads"):
    for s_id, points in splines_data.items():
        if len(points) < 2:
            continue
        
        road_actor = actor_subsystem.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
        if not road_actor:
            continue

        road_actor.set_actor_label(f"OSM_Road_{s_id}")
        road_actor.set_folder_path("OSM_Roads")
        
        spline_comp = unreal.new_object(unreal.SplineComponent, outer=road_actor, name=f"Road_Spline_{s_id}")
        
        try:
            spline_comp.set_editor_property("creation_method", unreal.ComponentCreationMethod.INSTANCE)
        except Exception:
            pass

        road_actor.set_editor_property("root_component", spline_comp)
        spline_comp.clear_spline_points()
        
        for pos in points:
            real_z = get_terrain_z(world, pos.x, pos.y, pos.z)
            spline_comp.add_spline_point(
                unreal.Vector(pos.x, pos.y, real_z),
                unreal.SplineCoordinateSpace.WORLD,
                update_spline=False,
            )
        
        spline_comp.update_spline()
        unreal.SystemLibrary.transact_object(road_actor)
        created_count += 1

unreal.log(f"處理完畢。共生成 {created_count} 條道路。")
unreal.log(f"📊 【球體】射線檢測報告 -> 貼合成功: {hit_count} 點 | 揮空: {miss_count} 點")