#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 KML 文件解析
用于验证 screw_shell.kml 文件是否能正确读取
"""

import xml.etree.ElementTree as ET

def test_kml_parsing(kml_path):
    """测试 KML 文件解析"""
    print(f"测试 KML 文件：{kml_path}")
    
    if not kml_path.exists():
        print(f"错误：KML 文件不存在：{kml_path}")
        return
    
    try:
        tree = ET.parse(kml_path)
        root = tree.getroot()
        
        # 命名空间
        ns = {
            'kml': 'http://www.opengis.net/kml/2.2',
            'gx': 'http://www.google.com/kml/ext/2.2'
        }
        
        # 查找 LineString 中的 coordinates
        coordinates_elem = root.find('.//kml:coordinates', ns)
        
        if coordinates_elem is None:
            # 尝试不带命名空间的查找
            coordinates_elem = root.find('.//coordinates')
        
        if coordinates_elem is None:
            print("错误：未找到 coordinates 元素")
            return
        
        # 解析坐标字符串
        coord_text = coordinates_elem.text.strip()
        coord_list = []
        
        for coord_str in coord_text.split():
            parts = coord_str.split(',')
            if len(parts) >= 2:
                try:
                    lon = float(parts[0])
                    lat = float(parts[1])
                    if -180 <= lon <= 180 and -90 <= lat <= 90:
                        coord_list.append((lon, lat))
                except ValueError:
                    continue
        
        if len(coord_list) > 0:
            print(f"\n✓ 成功解析 {len(coord_list)} 个路径点")
            print(f"\n前 5 个点：")
            for i, (lon, lat) in enumerate(coord_list[:5], 1):
                print(f"  {i}. ({lon:.8f}, {lat:.8f})")
            
            print(f"\n最后 5 个点：")
            for i, (lon, lat) in enumerate(coord_list[-5:], len(coord_list)-4):
                print(f"  {i}. ({lon:.8f}, {lat:.8f})")
            
            # 计算边界框
            lons = [p[0] for p in coord_list]
            lats = [p[1] for p in coord_list]
            print(f"\n路径范围：")
            print(f"  经度：{min(lons):.6f} ~ {max(lons):.6f}")
            print(f"  纬度：{min(lats):.6f} ~ {max(lats):.6f}")
            
        else:
            print("错误：未找到有效坐标")
    
    except Exception as e:
        print(f"错误：解析失败 - {e}")

if __name__ == "__main__":
    from pathlib import Path
    kml_file = Path(__file__).parent / "screw_shell.kml"
    test_kml_parsing(kml_file)
