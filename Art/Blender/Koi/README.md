# SK_Koi_Base – mô hình gốc cá Koi (F2)

Mô hình gốc dùng chung cho ba cá MVP (Kohaku, Showa Sanshoku, Ogon), theo Fish Design v1.0.

- Lưới: thân + vây ngực, vây bụng, vây lưng, vây hậu môn, vây đuôi, 2 cặp râu, mắt. ~2.600 tam giác (LOD0, ngân sách ~6.000).
- Kích thước: dài 0,52 m kể cả đuôi; hoa văn từng con là texture riêng trên cùng một UV.
- Hướng: đầu theo trục −Y trong Blender (thành +Z trong Unity khi xuất FBX mặc định), Z lên trên. Pivot ở giữa thân, ngang đường bên.
- UV: thân ở vùng v 0–0,70 (đường nối ở bụng, lưng liền mạch để vẽ hoa văn nhìn từ trên); các vây ở vùng v 0,72–1.
- Vật liệu: `M_Koi_Body`, `M_Koi_Fin`, `M_Koi_Eye`.
- Chưa có rig và animation (bước F3).

Tạo lại bằng script: `python Tools/Blender/build_koi_base.py <thư mục xuất>` (chạy với Blender Python hoặc gói `bpy`).
