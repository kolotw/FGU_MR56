import os
import bpy

# 1. 取得所有「被選取」的 Curve 物件（不只單一 active_object）
selected_curves = [
    obj for obj in bpy.context.selected_objects if obj.type == "CURVE"
]

if not selected_curves:
    print(
        "❌ 請先在 3D 視窗中選取你的道路 Curve 物件！（可按 A 全選所有道路）"
    )
else:
    filepath = bpy.path.abspath("//RoadSplinePoints.csv")

    with open(filepath, "w", encoding="utf-8") as f:
        # 寫入 CSV 標頭
        f.write("SplineID,PointIndex,X,Y,Z\n")

        global_spline_id = 0
        total_points = 0

        # 遍歷每一個選取的 Curve 物件
        for obj in selected_curves:
            # 遍歷該物件內部的每一條子 Spline
            for spline in obj.data.splines:
                points_data = (
                    spline.bezier_points
                    if spline.type == "BEZIER"
                    else spline.points
                )

                if not points_data:
                    continue

                for pt_idx, p in enumerate(points_data):
                    # 轉為世界座標 (World Position)
                    world_co = obj.matrix_world @ p.co

                    # Blender (X, Y, Z) ➔ UE5 (X, -Y, Z) 且 m ➔ cm (* 100)
                    ue_x = world_co.x * 100.0
                    ue_y = -world_co.y * 100.0
                    ue_z = world_co.z * 100.0

                    f.write(
                        f"{global_spline_id},{pt_idx},{ue_x:.4f},{ue_y:.4f},{ue_z:.4f}\n"
                    )
                    total_points += 1

                # 處理完一條 Spline，ID 就自動 +1
                global_spline_id += 1

    print(f"🎉 成功匯出！")
    print(
        f"共選取 {len(selected_curves)} 個物件，分拆出 {global_spline_id} 條獨立道路分支 (SplineID: 0 ~ {global_spline_id-1})，總計 {total_points} 個點位。"
    )