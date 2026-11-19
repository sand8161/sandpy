#############################################################################
#
# Description: Download year of SPC outlooks.
#
# Example command: python downloadDATdata.py 2025-01-01 2025-12-31 data/DAT --startTime 06:00:00 --endTime 18:00:00
#
# Author:    Thea Sandmael - 20250508
# Last edit: Thea Sandmael - 20250508
#
#############################################################################

import argparse
import base64
import json
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from html import escape
import geopandas as gpd
import pandas as pd
import requests
from os import makedirs, path
from sys import argv

try:
   from tqdm import tqdm
except ImportError:
   tqdm = None

def _to_qgis_color(color, fallback="0,0,0,255"):
   if isinstance(color, list) and len(color) >= 4:
      return f"{int(color[0])},{int(color[1])},{int(color[2])},{int(color[3])}"
   return fallback

def _dat_fallback_color(value_text, default="0,0,0,255"):
   fallback_by_label = {
      "EF5": "168,0,132,255",
      "EF4": "230,0,0,255",
      "EF3+": "230,152,0,255",
      "EF3": "230,152,0,255",
      "EF2": "255,255,0,255",
      "EF1": "85,255,0,255",
      "EF0": "0,255,197,255",
      "EFU": "156,156,156,255",
      "TSTM": "211,255,190,255",
      "TSTM/Wind": "211,255,190,255",
      "Wind": "211,255,190,255",
      "Tropical": "255,255,0,255",
      "N/A": "190,232,255,255",
      "UNKNOWN": "190,232,255,255",
      "<Null>": "190,232,255,255",
   }
   return fallback_by_label.get(str(value_text), default)

def _dat_fallback_kml_color(value_text, default="ff000000"):
   qgis_color = _dat_fallback_color(value_text, "0,0,0,255")
   try:
      r, g, b, a = [int(x) for x in qgis_color.split(",")]
      return f"{a:02x}{b:02x}{g:02x}{r:02x}"
   except Exception:
      return default

def _unique_value_infos(renderer):
   infos = []

   # Prefer grouped classes when available; they contain explicit descriptions
   # and complete value lists used by DAT for points/paths/polygons.
   for group in renderer.get("uniqueValueGroups", []):
      for cls in group.get("classes", []):
         label = cls.get("label", "")
         description = cls.get("description", label)
         symbol = cls.get("symbol", {})
         for values in cls.get("values", []):
            if isinstance(values, list):
               for value in values:
                  infos.append({"value": value, "label": label, "description": description, "symbol": symbol})
            else:
               infos.append({"value": values, "label": label, "description": description, "symbol": symbol})

   if len(infos) > 0:
      return infos

   # Fallback for services that only expose uniqueValueInfos.
   for info in renderer.get("uniqueValueInfos", []):
      infos.append({
         "value": info.get("value"),
         "label": info.get("label", ""),
         "description": info.get("label", ""),
         "symbol": info.get("symbol", {}),
      })

   return infos

def extract_symbol_descriptions(plotting_info):
   renderer = plotting_info.get("renderer", {})
   if renderer.get("type") != "uniqueValue":
      return []

   field_name = renderer.get("field1")
   infos = _unique_value_infos(renderer)
   descriptions = []

   for info in infos:
      symbol = info.get("symbol", {})
      descriptions.append({
         "value": info.get("value"),
         "label": info.get("label", ""),
         "description": info.get("description", info.get("label", "")),
         "field": field_name,
         "symbolType": symbol.get("type"),
         "symbolStyle": symbol.get("style"),
         "color": symbol.get("color"),
         "width": symbol.get("width"),
         "size": symbol.get("size"),
         "outline": symbol.get("outline"),
      })

   return descriptions

def _sanitize_file_part(text):
   safe = "".join(ch if ch.isalnum() or ch in ["-", "_"] else "_" for ch in str(text))
   return safe.strip("_") or "symbol"

def _write_point_symbol_png(output_vector_file, value_text, symbol, symbol_dir=None):
   if symbol.get("type") != "esriPMS":
      return None

   image_data = symbol.get("imageData")
   if not image_data:
      return None

   if symbol_dir is None:
      symbol_dir = path.splitext(output_vector_file)[0] + "_symbols"
   makedirs(symbol_dir, exist_ok=True)

   safe_value = _sanitize_file_part(value_text)
   file_name = f"{safe_value}_{symbol.get('url', 'icon')}.png"
   png_path = path.abspath(path.join(symbol_dir, file_name))

   if not path.exists(png_path):
      try:
         with open(png_path, "wb") as f:
            f.write(base64.b64decode(image_data))
      except Exception:
         return None

   return png_path

def _to_kml_color(color, fallback="ff000000"):
   if isinstance(color, list) and len(color) >= 4:
      r, g, b, a = [int(c) for c in color[:4]]
      return f"{a:02x}{b:02x}{g:02x}{r:02x}"
   return fallback

def _coords_text(coords):
   return " ".join([f"{x},{y}" for x, y in coords])

def _append_kml_geometry(parent, geom):
   if geom is None or geom.is_empty:
      return

   geom_type = geom.geom_type

   if geom_type == "Point":
      point = ET.SubElement(parent, "Point")
      ET.SubElement(point, "coordinates").text = f"{geom.x},{geom.y}"
      return

   if geom_type == "LineString":
      line = ET.SubElement(parent, "LineString")
      ET.SubElement(line, "coordinates").text = _coords_text(list(geom.coords))
      return

   if geom_type == "Polygon":
      poly = ET.SubElement(parent, "Polygon")
      outer = ET.SubElement(poly, "outerBoundaryIs")
      outer_ring = ET.SubElement(outer, "LinearRing")
      ET.SubElement(outer_ring, "coordinates").text = _coords_text(list(geom.exterior.coords))
      for interior in geom.interiors:
         inner = ET.SubElement(poly, "innerBoundaryIs")
         inner_ring = ET.SubElement(inner, "LinearRing")
         ET.SubElement(inner_ring, "coordinates").text = _coords_text(list(interior.coords))
      return

   if geom_type.startswith("Multi") or geom_type == "GeometryCollection":
      multi = ET.SubElement(parent, "MultiGeometry")
      for part in geom.geoms:
         _append_kml_geometry(multi, part)

def write_styled_kml_and_kmz(gdf_kml, plotting_info, output_kml_file, write_kml_file=True):
   renderer = plotting_info.get("renderer", {})
   if renderer.get("type") != "uniqueValue":
      gdf_kml.to_file(output_kml_file, driver="KML")
      print(f"Successfully saved {output_kml_file}!")
      return

   attr = renderer.get("field1")
   infos = _unique_value_infos(renderer)
   if not attr or len(infos) == 0:
      gdf_kml.to_file(output_kml_file, driver="KML")
      print(f"Successfully saved {output_kml_file}!")
      return

   layer_name = plotting_info.get("layerName", "DAT")
   geom_type = plotting_info.get("geometryType", "")

   icon_dir = path.splitext(output_kml_file)[0] + "_symbols"
   icon_dir_name = path.basename(icon_dir)

   grouped = {}
   for info in infos:
      symbol = info.get("symbol", {})
      label = str(info.get("label", info.get("value", "")))
      description = str(info.get("description", label))
      key = json.dumps(symbol, sort_keys=True) + "||" + label + "||" + description
      if key not in grouped:
         grouped[key] = {
            "symbol": symbol,
            "label": label,
            "description": description,
            "values": [],
         }
      grouped[key]["values"].append(info.get("value"))

   style_by_value = {}
   style_defs = []
   for i, group in enumerate(grouped.values()):
      style_id = f"style_{i}"
      symbol = group["symbol"]
      for value in group["values"]:
         style_by_value["" if value is None else str(value)] = style_id
      style_defs.append((style_id, symbol, group["label"]))

   na_style_id = (
      style_by_value.get("N/A")
      or style_by_value.get("UNKNOWN")
      or style_by_value.get("<Null>")
      or style_by_value.get("<NULL>")
      or style_by_value.get("")
   )

   ns = "http://www.opengis.net/kml/2.2"
   ET.register_namespace("", ns)
   kml = ET.Element(f"{{{ns}}}kml")
   doc = ET.SubElement(kml, "Document")
   ET.SubElement(doc, "name").text = layer_name

   for style_id, symbol, label in style_defs:
      style_elem = ET.SubElement(doc, "Style", id=style_id)
      sym_type = symbol.get("type", "")

      if geom_type == "esriGeometryPoint":
         icon_style = ET.SubElement(style_elem, "IconStyle")
         size = symbol.get("size", max(symbol.get("width", 12), symbol.get("height", 12)))
         ET.SubElement(icon_style, "scale").text = str(max(float(size) / 10.0, 0.6))

         icon_href = "http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png"
         if sym_type == "esriPMS":
            # Keep original PNG colors; black tint was caused by applying a black IconStyle color.
            ET.SubElement(icon_style, "color").text = "ffffffff"
            icon_path = _write_point_symbol_png(output_kml_file, label, symbol, symbol_dir=icon_dir)
            if icon_path is not None:
               icon_href = f"{icon_dir_name}/{path.basename(icon_path)}"
         else:
            ET.SubElement(icon_style, "color").text = _to_kml_color(symbol.get("color"), "ff000000")

         icon = ET.SubElement(icon_style, "Icon")
         ET.SubElement(icon, "href").text = icon_href

      elif geom_type == "esriGeometryPolyline":
         line_style = ET.SubElement(style_elem, "LineStyle")
         ET.SubElement(line_style, "color").text = _dat_fallback_kml_color(label, _to_kml_color(symbol.get("color"), "ff000000"))
         ET.SubElement(line_style, "width").text = str(symbol.get("width", 1))

      elif geom_type == "esriGeometryPolygon":
         outline = symbol.get("outline", {})
         line_style = ET.SubElement(style_elem, "LineStyle")
         ET.SubElement(line_style, "color").text = _to_kml_color(outline.get("color"), "ff6e6e6e")
         ET.SubElement(line_style, "width").text = str(outline.get("width", 0.4))

         poly_style = ET.SubElement(style_elem, "PolyStyle")
         fill_color = _to_kml_color(symbol.get("color"), "ffbfe8ff")
         ET.SubElement(poly_style, "color").text = "88" + fill_color[2:]

   for _, row in gdf_kml.iterrows():
      placemark = ET.SubElement(doc, "Placemark")
      point_name = row.get("Name", "DAT feature")
      if geom_type == "esriGeometryPoint" and attr in row:
         raw_label_value = row.get(attr)
         if pd.isna(raw_label_value) or str(raw_label_value).strip() == "":
            point_name = "N/A"
         else:
            point_name = raw_label_value
      ET.SubElement(placemark, "name").text = str(point_name)
      ET.SubElement(placemark, "description").text = str(row.get("Description", ""))

      raw_value = row.get(attr)
      value_key = "" if pd.isna(raw_value) else str(raw_value)
      is_empty_value = (pd.isna(raw_value) or value_key.strip() == "")

      style_id = style_by_value.get(value_key)
      if is_empty_value and na_style_id is not None:
         style_id = na_style_id
      if style_id is None:
         style_id = next(iter(style_by_value.values()), None)
      if style_id is not None:
         ET.SubElement(placemark, "styleUrl").text = f"#{style_id}"

      _append_kml_geometry(placemark, row.geometry)

   tree = ET.ElementTree(kml)
   kml_bytes = ET.tostring(kml, encoding="utf-8", xml_declaration=True)

   if write_kml_file:
      tree.write(output_kml_file, encoding="utf-8", xml_declaration=True)
      print(f"Successfully saved {output_kml_file}!")

   kmz_file = path.splitext(output_kml_file)[0] + ".kmz"
   with zipfile.ZipFile(kmz_file, "w", zipfile.ZIP_DEFLATED) as zf:
      zf.writestr(path.basename(output_kml_file), kml_bytes)
      if path.exists(icon_dir):
         for file_name in os.listdir(icon_dir):
            icon_path = path.join(icon_dir, file_name)
            if path.isfile(icon_path):
               zf.write(icon_path, arcname=path.join(icon_dir_name, file_name))
   print(f"Successfully saved {kmz_file}!")

def _symbol_xml(symbol, geom_type, value_text="", marker_image_source=None):
   sym_type = symbol.get("type", "")

   if geom_type == "esriGeometryPolyline":
      line_color = _dat_fallback_color(value_text, _to_qgis_color(symbol.get("color"), "0,0,0,255"))
      width = 1
      return f'''      <symbol alpha="1" clip_to_extent="1" type="line" name="{{name}}">
        <layer class="SimpleLine" enabled="1" locked="0" pass="0">
          <Option type="Map">
            <Option name="align_dash_pattern" value="0" type="QString"/>
            <Option name="capstyle" value="square" type="QString"/>
            <Option name="customdash" value="5;2" type="QString"/>
            <Option name="customdash_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="customdash_unit" value="MM" type="QString"/>
            <Option name="dash_pattern_offset" value="0" type="QString"/>
            <Option name="dash_pattern_offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="dash_pattern_offset_unit" value="MM" type="QString"/>
            <Option name="draw_inside_polygon" value="0" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="line_color" value="{line_color}" type="QString"/>
            <Option name="line_style" value="solid" type="QString"/>
            <Option name="line_width" value="{width}" type="QString"/>
            <Option name="line_width_unit" value="MM" type="QString"/>
            <Option name="offset" value="0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="ring_filter" value="0" type="QString"/>
            <Option name="trim_distance_end" value="0" type="QString"/>
            <Option name="trim_distance_end_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="trim_distance_end_unit" value="MM" type="QString"/>
            <Option name="trim_distance_start" value="0" type="QString"/>
            <Option name="trim_distance_start_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="trim_distance_start_unit" value="MM" type="QString"/>
            <Option name="tweak_dash_pattern_on_corners" value="0" type="QString"/>
            <Option name="use_custom_dash" value="0" type="QString"/>
            <Option name="width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
          </Option>
        </layer>
      </symbol>'''

   if geom_type == "esriGeometryPolygon":
      fill_color = _to_qgis_color(symbol.get("color"), "190,232,255,255")
      outline = symbol.get("outline", {})
      outline_color = _to_qgis_color(outline.get("color"), "110,110,110,255")
      outline_width = outline.get("width", 0.4)
      return f'''      <symbol alpha="1" clip_to_extent="1" type="fill" name="{{name}}">
        <layer class="SimpleFill" enabled="1" locked="0" pass="0">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="{fill_color}" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="{outline_color}" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="{outline_width}" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
        </layer>
      </symbol>'''

   # For picture marker symbols, use the decoded PNG directly in QGIS.
   if marker_image_source is not None:
      marker_size = symbol.get("size", max(symbol.get("width", 12), symbol.get("height", 12)) / 3)
      image_file_xml = escape(marker_image_source.replace("\\", "/"))
      return f'''      <symbol alpha="1" clip_to_extent="1" type="marker" name="{{name}}">
        <layer class="RasterMarker" enabled="1" locked="0" pass="0">
          <Option type="Map">
            <Option name="angle" value="0" type="QString"/>
            <Option name="fixedAspectRatio" value="0" type="QString"/>
            <Option name="horizontal_anchor_point" value="1" type="QString"/>
            <Option name="imageFile" value="{image_file_xml}" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="scale_method" value="diameter" type="QString"/>
            <Option name="size" value="{marker_size}" type="QString"/>
            <Option name="size_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="size_unit" value="MM" type="QString"/>
            <Option name="vertical_anchor_point" value="1" type="QString"/>
          </Option>
        </layer>
      </symbol>'''

   # Point fallback: use simple marker based on color/size when available.
   # Many DAT point classes use esriPMS icons without explicit RGBA color.
   # Use an EF-based fallback color map so categories are still visually distinct in QGIS.
   fallback_by_label = {
      "EF5": "168,0,132,255",
      "EF4": "230,0,0,255",
      "EF3+": "230,152,0,255",
      "EF3": "230,152,0,255",
      "EF2": "255,255,0,255",
      "EF1": "85,255,0,255",
      "EF0": "0,255,197,255",
      "EFU": "156,156,156,255",
      "TSTM": "211,255,190,255",
      "TSTM/Wind": "211,255,190,255",
      "Wind": "211,255,190,255",
      "Tropical": "255,255,0,255",
      "N/A": "190,232,255,255",
      "UNKNOWN": "190,232,255,255",
      "<Null>": "190,232,255,255",
   }

   marker_color = _to_qgis_color(symbol.get("color"), fallback_by_label.get(value_text, "0,0,0,255"))
   marker_size = symbol.get("size", max(symbol.get("width", 9), symbol.get("height", 9)) / 3)
   outline = symbol.get("outline", {})
   outline_color = _to_qgis_color(outline.get("color"), "0,0,0,255")

   # DAT point symbology is mostly picture markers that visually appear as
   # inverted triangles. Preserve circles for true esriSMS circle symbols.
   marker_name = "triangle"
   marker_angle = "180"
   if sym_type == "esriSMS":
      # ArcGIS simple marker sizes are much larger than the picture marker icons
      # used by most DAT classes. Scale them down to match.
      marker_size = 3
      sms_style = str(symbol.get("style", "")).lower()
      if "circle" in sms_style:
         marker_name = "circle"
         marker_angle = "0"
      elif "diamond" in sms_style:
         marker_name = "diamond"
         marker_angle = "0"
      elif "square" in sms_style:
         marker_name = "square"
         marker_angle = "0"

   return f'''      <symbol alpha="1" clip_to_extent="1" type="marker" name="{{name}}">
        <layer class="SimpleMarker" enabled="1" locked="0" pass="0">
          <Option type="Map">
            <Option name="angle" value="{marker_angle}" type="QString"/>
            <Option name="cap_style" value="square" type="QString"/>
            <Option name="color" value="{marker_color}" type="QString"/>
            <Option name="horizontal_anchor_point" value="1" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="name" value="{marker_name}" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="{outline_color}" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0" type="QString"/>
            <Option name="outline_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="scale_method" value="diameter" type="QString"/>
            <Option name="size" value="{marker_size}" type="QString"/>
            <Option name="size_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="size_unit" value="MM" type="QString"/>
            <Option name="vertical_anchor_point" value="1" type="QString"/>
          </Option>
        </layer>
      </symbol>'''

def write_qgis_style_file(output_vector_file, plotting_info):
   renderer = plotting_info.get("renderer", {})
   if renderer.get("type") != "uniqueValue":
      return

   attr = renderer.get("field1")
   if not attr:
      return

   infos = _unique_value_infos(renderer)
   if len(infos) == 0:
      return

   geom_type = plotting_info.get("geometryType", "")
   layer_name = escape(plotting_info.get("layerName", "DAT"))

   # Build rule-based groups so one rule can represent multiple values.
   grouped = {}
   for info in infos:
      symbol = info.get("symbol", {})
      label = str(info.get("label", info.get("value", "")))
      description = str(info.get("description", info.get("label", "")))
      group_key = json.dumps(symbol, sort_keys=True) + "||" + description
      if group_key not in grouped:
         grouped[group_key] = {
            "symbol": symbol,
            "labels": [],
            "description": description,
            "values": [],
         }
      grouped[group_key]["labels"].append(label)
      grouped[group_key]["values"].append(info.get("value"))

   rules = []
   symbols = []
   for i, group in enumerate(grouped.values()):
      symbol = group["symbol"]
      values = list(dict.fromkeys(group["values"]))

      value_strings = ["" if v is None else str(v) for v in values]
      common_label = group["labels"][0] if len(group["labels"]) > 0 else (value_strings[0] if len(value_strings) > 0 else "")
      description = group["description"]
      rule_label = common_label

      def _sql_quote(v):
         return "'" + str(v).replace("'", "''") + "'"

      non_null_values = [v for v in values if v is not None]
      has_null = any(v is None for v in values)
      is_na_group = (
         common_label.strip().upper() == "N/A"
         or any(("" if v is None else str(v).strip().upper()) in ["N/A", "UNKNOWN", "<NULL>"] for v in values)
      )

      if len(non_null_values) == 0 and has_null:
         rule_expr = f'"{attr}" IS NULL'
      elif len(non_null_values) == 1 and not has_null:
         rule_expr = f'"{attr}" = {_sql_quote(non_null_values[0])}'
      else:
         in_list = ", ".join(_sql_quote(v) for v in non_null_values)
         if has_null:
            rule_expr = f'("{attr}" IN ({in_list}) OR "{attr}" IS NULL)'
         else:
            rule_expr = f'"{attr}" IN ({in_list})'

      if is_na_group:
         rule_expr = f'({rule_expr} OR trim(coalesce("{attr}", \"\")) = \"\")'

      rules.append(f'      <rule symbol="{i}" filter="{escape(rule_expr)}" label="{escape(rule_label)}" key="rule_{i}"/>')

      marker_image_source = None
      if geom_type == "esriGeometryPoint":
         marker_image_source = _write_point_symbol_png(output_vector_file, value_strings[0] if len(value_strings) > 0 else f"value_{i}", symbol)
      symbol_xml = _symbol_xml(symbol, geom_type, value_strings[0] if len(value_strings) > 0 else "", marker_image_source).replace("{name}", str(i))
      symbols.append(symbol_xml)

   qml_text = f'''<?xml version="1.0" encoding="UTF-8"?>
<qgis version="3.34.0" styleCategories="Symbology">
  <renderer-v2 type="RuleRenderer" enableorderby="0" forceraster="0" symbollevels="0">
    <rules key="root">
{chr(10).join(rules)}
    </rules>
    <symbols>
{chr(10).join(symbols)}
    </symbols>
    <source-symbol>
      <symbol alpha="1" clip_to_extent="1" type="{('fill' if geom_type == 'esriGeometryPolygon' else 'line' if geom_type == 'esriGeometryPolyline' else 'marker')}" name="0"/>
    </source-symbol>
    <rotation/>
    <sizescale/>
  </renderer-v2>
  <layerGeometryType>{2 if geom_type == 'esriGeometryPolygon' else 1 if geom_type == 'esriGeometryPolyline' else 0}</layerGeometryType>
  <layername>{layer_name}</layername>
</qgis>
'''

   qml_file = path.splitext(output_vector_file)[0] + ".qml"
   with open(qml_file, "w") as f:
      f.write(qml_text)
   print(f"Successfully saved {qml_file}!")

def build_kml_export_gdf(gdf):
   gdf_kml = gdf.copy()

   # Convert datetimes to readable text for KML popups.
   for col in gdf_kml.columns:
      if col == "geometry":
         continue
      if pd.api.types.is_datetime64_any_dtype(gdf_kml[col]):
         gdf_kml[col] = gdf_kml[col].astype(str)

   non_geom_cols = [col for col in gdf_kml.columns if col != "geometry"]

   if "event_id" in gdf_kml.columns:
      gdf_kml["Name"] = gdf_kml["event_id"].fillna("DAT feature").astype(str)
   elif "objectid" in gdf_kml.columns:
      gdf_kml["Name"] = gdf_kml["objectid"].apply(lambda x: f"Feature {x}")
   else:
      gdf_kml["Name"] = [f"Feature {i + 1}" for i in range(len(gdf_kml))]

   def _build_description(row):
      rows = []
      for col in non_geom_cols:
         val = row.get(col, "")
         if pd.isna(val):
            val = ""
         rows.append(f"<tr><th align='left'>{escape(str(col))}</th><td>{escape(str(val))}</td></tr>")
      return "<table>" + "".join(rows) + "</table>"

   gdf_kml["Description"] = gdf_kml.apply(_build_description, axis=1)

   # Keep all original attributes plus explicit Name/Description so KML viewers
   # expose more than default first fields.
   keep_cols = ["Name", "Description"] + [col for col in non_geom_cols if col not in ["Name", "Description"]] + ["geometry"]
   gdf_kml = gdf_kml[keep_cols]

   return gdf_kml

def _to_utc_datetime(series):
   if series is None:
      return pd.Series([pd.NaT])

   numeric = pd.to_numeric(series, errors="coerce")
   valid_numeric = numeric.dropna()

   if len(valid_numeric) > 0:
      median_abs = valid_numeric.abs().median()
      if median_abs > 1e17:
         unit = "ns"
      elif median_abs > 1e14:
         unit = "us"
      elif median_abs > 1e11:
         unit = "ms"
      else:
         unit = "s"
      return pd.to_datetime(numeric, unit=unit, utc=True, errors="coerce")

   return pd.to_datetime(series, utc=True, errors="coerce")

def _extract_hhmm(series):
   values = []
   for val in series:
      if pd.isna(val):
         values.append(pd.NA)
         continue

      text = str(val)
      digits = re.sub(r"\D", "", text)
      if len(digits) >= 4:
         values.append(digits[:4])
      else:
         values.append(pd.NA)

   return pd.Series(values, index=series.index, dtype="object")

def add_extracted_time_columns(gdf):
   stormdate_dt = pd.Series(pd.NaT, index=gdf.index)
   if "stormdate" in gdf.columns:
      stormdate_dt = _to_utc_datetime(gdf["stormdate"])

   gdf["year"] = stormdate_dt.dt.strftime("%Y")
   gdf["month"] = stormdate_dt.dt.strftime("%m")
   gdf["day"] = stormdate_dt.dt.strftime("%d")

   if "stormtime" in gdf.columns:
      stormtime_dt = _to_utc_datetime(gdf["stormtime"])
      stormtime_hhmm = _extract_hhmm(gdf["stormtime"])
      parsed_hhmm = stormtime_dt.dt.strftime("%H%M")
      gdf["time"] = parsed_hhmm.where(stormtime_dt.notna(), stormtime_hhmm)
   else:
      gdf["time"] = stormdate_dt.dt.strftime("%H%M")

   gdf["timestamp"] = stormdate_dt.dt.strftime("%Y%m%d") + "-" + gdf["time"].fillna("")

   def _make_event_timestamp(time_field_names):
      for field_name in time_field_names:
         if field_name not in gdf.columns:
            continue

         field_dt = _to_utc_datetime(gdf[field_name])
         hhmm = field_dt.dt.strftime("%H%M")
         hhmm = hhmm.where(field_dt.notna(), _extract_hhmm(gdf[field_name]))
         return stormdate_dt.dt.strftime("%Y%m%d") + "-" + hhmm.fillna("")

      return None

   begin_ts = _make_event_timestamp(["starttime", "starttimez"])
   if begin_ts is not None:
      gdf["beginTimestamp"] = begin_ts

   end_ts = _make_event_timestamp(["endtime", "endtimez"])
   if end_ts is not None:
      gdf["endTimestamp"] = end_ts

   gdf.sort_values(by="timestamp", inplace=True, ignore_index=True)
   return gdf

def add_point_attachment_links(gdf, layer_id, existing_image_by_oid=None):
   if existing_image_by_oid is None:
      existing_image_by_oid = {}

   # Find object id field regardless of case.
   oid_col = None
   for col in gdf.columns:
      if str(col).lower() == "objectid":
         oid_col = col
         break

   if oid_col is None:
      gdf["image_full"] = pd.NA
      print("No OBJECTID field found for points. Added empty image_full column.")
      return gdf

   all_object_ids = []
   for val in gdf[oid_col].dropna().tolist():
      try:
         all_object_ids.append(int(val))
      except Exception:
         continue

   all_object_ids = sorted(set(all_object_ids))
   if len(all_object_ids) == 0:
      gdf["image_full"] = pd.NA
      return gdf

   # Skip fetching for OIDs that already have image URLs from a prior run.
   object_ids = [oid for oid in all_object_ids if oid not in existing_image_by_oid]
   if len(existing_image_by_oid) > 0 and len(object_ids) < len(all_object_ids):
      skipped = len(all_object_ids) - len(object_ids)
      print(f"Skipping {skipped} point(s) with existing image URLs; fetching {len(object_ids)} new.")

   query_url = f"https://services.dat.noaa.gov/arcgis/rest/services/nws_damageassessmenttoolkit/DamageViewer/FeatureServer/{layer_id}/queryAttachments"
   link_root = f"https://services.dat.noaa.gov/arcgis/rest/services/nws_damageassessmenttoolkit/DamageViewer/MapServer/{layer_id}"

   links_by_oid = {}
   if len(object_ids) > 0:
      batch_size = 100
      batch_starts = range(0, len(object_ids), batch_size)

      print("Fetching point DAT image URLs:")

      import time

      for batch_num, i in enumerate(tqdm(batch_starts) if tqdm is not None else batch_starts, 1):
         batch = object_ids[i:i + batch_size]
         params = {"f": "json",
                   "objectIds": ",".join(str(x) for x in batch)}

         # Retry logic with exponential backoff
         max_retries = 3
         for attempt in range(max_retries):
            try:
               response = requests.get(query_url, params=params, timeout=60)
               if response.status_code != 200:
                  if response.status_code == 429:  # Rate limit
                     wait_time = (2 ** attempt) * 5
                     print(f"Batch {batch_num}: Rate limited, waiting {wait_time}s...")
                     time.sleep(wait_time)
                     continue
                  print(f"HTTP Error batch {batch_num}: {response.status_code}")
                  break

               data = response.json()
               if "error" in data:
                  print(f"ArcGIS Error batch {batch_num}: {data['error']}")
                  break

               for group in data.get("attachmentGroups", []):
                  parent_oid = group.get("parentObjectId")
                  if parent_oid is None:
                     continue

                  links = []
                  for attachment in group.get("attachmentInfos", []):
                     attachment_id = attachment.get("id")
                     if attachment_id is not None:
                        links.append(f"{link_root}/{int(parent_oid)}/attachments/{int(attachment_id)}")

                  if links:
                     links_by_oid[int(parent_oid)] = links

               break  # Success, exit retry loop

            except requests.exceptions.Timeout:
               if attempt < max_retries - 1:
                  wait_time = (2 ** attempt) * 5
                  print(f"Batch {batch_num}: Timeout, retrying in {wait_time}s...")
                  time.sleep(wait_time)
               else:
                  print(f"Batch {batch_num}: Timeout after {max_retries} attempts")
            except Exception as e:
               print(f"Batch {batch_num}: {e}")
               break

   def _format_links(oid):
      try:
         oid_int = int(oid)
      except Exception:
         return pd.NA

      # Prefer freshly fetched links; fall back to existing ones from prior run.
      links = links_by_oid.get(oid_int)
      if links is not None and len(links) > 0:
         return ";;".join(links)
      existing = existing_image_by_oid.get(oid_int)
      if existing:
         return existing
      return pd.NA

   gdf["image_full"] = gdf[oid_col].apply(_format_links)
   return gdf

def build_date_token(start_date, end_date):
   # If full calendar year is requested, use year only in filenames.
   if (
      len(start_date) == 10 and len(end_date) == 10
      and start_date[5:] == "01-01"
      and end_date[5:] == "12-31"
      and start_date[:4] == end_date[:4]
   ):
      return start_date[:4]

   return f"{start_date}_{end_date}"

def main(start_date, end_date, output_dir, start_time="00:00:00", end_time="23:59:59", write_csv=True, write_shp=True, write_kml=False, write_kmz=False, skip_images=False, write_points=True, write_lines=True, write_polygons=True):
   layer_map = {}
   if write_points:
      layer_map["points"] = 0
   if write_lines:
      layer_map["paths"] = 1
   if write_polygons:
      layer_map["polygons"] = 2

   if len(layer_map) == 0:
      print("No geometry layers selected; nothing to export.")
      return
   date_token = build_date_token(start_date, end_date)

   write_plotting_info = write_shp or write_kml or write_kmz

   for label, layer_id in layer_map.items():
      gdf = fetch_layer_gdf(layer_id, label, start_date, end_date, start_time, end_time)
      if gdf is None or gdf.empty:
         continue

      if label == "points" and not skip_images:
         csv_file_check = path.join(output_dir, f"{date_token}_DAT_{label}.csv")
         existing_image_by_oid = {}
         if path.exists(csv_file_check):
            try:
               existing_df = pd.read_csv(csv_file_check, low_memory=False)
               existing_oid_col = next((c for c in existing_df.columns if str(c).lower() == "objectid"), None)
               if existing_oid_col is not None and "image_full" in existing_df.columns:
                  for _, erow in existing_df.iterrows():
                     oid_val = erow[existing_oid_col]
                     img_val = erow["image_full"]
                     if pd.notna(img_val) and str(img_val).strip() not in ["", "-99900", "nan"]:
                        try:
                           existing_image_by_oid[int(oid_val)] = str(img_val)
                        except Exception:
                           pass
                  print(f"Found existing image URLs for {len(existing_image_by_oid)} point(s) in {csv_file_check}.")
            except Exception as e:
               print(f"Could not read existing CSV for image reuse: {e}")
         gdf = add_point_attachment_links(gdf, layer_id, existing_image_by_oid=existing_image_by_oid)

      gdf = add_extracted_time_columns(gdf)

      if write_plotting_info:
         plotting_info = fetch_plotting_info(layer_id, label)

      if write_shp:
         shp_file = path.join(output_dir, f"{date_token}_DAT_{label}.shp")
         # Rename columns exceeding 10 characters for ESRI Shapefile compatibility
         gdf_shp = gdf.copy()
         
         # Mapping for common long field names to 10-char alternatives
         field_name_map = {
            "created_date": "createDate",
            "last_edited_date": "lstEdtDate",
            "Shape__Area": "ShapeArea",
            "Shape__Length": "ShapeLen",
            "stormdate_readable": "sdateRead",
            "beginTimestamp": "beginTimeS",
            "endTimestamp": "endTimeS",
            "gps_horiz_accuracy": "gpsHorzAcc",
         }
         
         rename_map = {}
         for col in gdf_shp.columns:
            if len(col) > 10:
               # Check if column has a mapping
               if col in field_name_map:
                  new_col = field_name_map[col]
               else:
                  # Fallback: truncate to 10 characters
                  new_col = col[:10]
               
               # Handle collisions by adding a suffix
               counter = 0
               base_col = new_col
               while new_col in gdf_shp.columns and new_col != col:
                  counter += 1
                  new_col = base_col[:-len(str(counter))] + str(counter)
               rename_map[col] = new_col
         
         if rename_map:
            gdf_shp = gdf_shp.rename(columns=rename_map)

         # Convert any numeric column with epoch-ms values to readable strings
         # so they don't overflow the shapefile numeric field width.
         msMin, msMax = -9.007199254e15, 9.007199254e15
         for col in gdf_shp.columns:
            if col == "geometry":
               continue
            numeric = pd.to_numeric(gdf_shp[col], errors="coerce")
            validNumeric = numeric.dropna()
            if len(validNumeric) == 0 or validNumeric.abs().median() <= 1e11:
               continue
            # Looks like epoch-ms; convert to readable string
            safeNumeric = numeric.where(numeric.between(msMin, msMax))
            gdf_shp[col] = safeNumeric.apply(
               lambda v: pd.to_datetime(v, unit="ms", utc=True).strftime("%Y%m%d-%H%M") if pd.notna(v) else pd.NA
            )

         import warnings

         # Check for fields that will be truncated to 254 chars in Shapefile
         truncated_fields = []
         for col in gdf_shp.columns:
            if gdf_shp[col].dtype == 'object':  # String field
               max_len = gdf_shp[col].astype(str).str.len().max()
               if max_len > 254:
                  truncated_fields.append((col, int(max_len)))
         
         if truncated_fields:
            print("\nNote: The following text fields exceed 254-character Shapefile limit and will be truncated:")
            for field, length in sorted(truncated_fields, key=lambda x: -x[1]):
               print(f"  • {field}: max length {length} → 254 characters")
            print()
            for field, _ in truncated_fields:
               gdf_shp[field] = gdf_shp[field].apply(lambda v: v[:254] if isinstance(v, str) else v)

         with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message=".*GeoSeries.notna.*")
            warnings.filterwarnings("ignore", message=".*Field .* create as date field.*")
            warnings.filterwarnings("ignore", message=".*of field .* has been truncated to 254 characters.*")
            gdf_shp.to_file(shp_file)
         print(f"Successfully saved {shp_file}!")
         if plotting_info is not None:
            write_qgis_style_file(shp_file, plotting_info)

      if write_csv:
         csv_file = path.join(output_dir, f"{date_token}_DAT_{label}.csv")
         csv_df = gdf.copy()
         strCols = csv_df.select_dtypes(include="object").columns
         for col in strCols:
            csv_df[col] = csv_df[col].where(~csv_df[col].astype(str).str.fullmatch(r"\s*", na=False), other=pd.NA)
            csv_df[col] = csv_df[col].where(~csv_df[col].astype(str).str.fullmatch(r"(?i)\s*(null|n/a)\s*", na=False), other=pd.NA)
         csv_df = csv_df.replace(-99, pd.NA).infer_objects(copy=False)
         csv_df = csv_df.replace("-99", pd.NA).infer_objects(copy=False)
         # Move geometry column to the end
         if "geometry" in csv_df.columns:
            cols = [c for c in csv_df.columns if c != "geometry"] + ["geometry"]
            csv_df = csv_df[cols]
         csv_df.to_csv(csv_file, index=False, na_rep="-99900")
         print(f"Successfully saved {csv_file}!")

      if write_kml or write_kmz:
         gdf_kml = build_kml_export_gdf(gdf)

         if plotting_info is not None:
            kml_file = path.join(output_dir, f"{date_token}_DAT_{label}.kml")
            write_styled_kml_and_kmz(gdf_kml, plotting_info, kml_file, write_kml_file=write_kml)
         else:
            if write_kml:
               kml_file = path.join(output_dir, f"{date_token}_DAT_{label}.kml")
               gdf_kml.to_file(kml_file, driver="KML")
               print(f"Successfully saved {kml_file}!")

            if write_kmz:
               kmz_file = path.join(output_dir, f"{date_token}_DAT_{label}.kmz")
               kml_file = path.join(output_dir, f"{date_token}_DAT_{label}.kml")
               if not path.exists(kml_file):
                  gdf_kml.to_file(kml_file, driver="KML")
               with zipfile.ZipFile(kmz_file, "w", zipfile.ZIP_DEFLATED) as zf:
                  zf.write(kml_file, arcname=path.basename(kml_file))
               if not write_kml and path.exists(kml_file):
                  os.remove(kml_file)
               print(f"Successfully saved {kmz_file}!")

def fetch_plotting_info(layer_id, label):
   url = f"https://services.dat.noaa.gov/arcgis/rest/services/nws_damageassessmenttoolkit/DamageViewer/FeatureServer/{layer_id}"
   response = requests.get(url, params={"f": "json"})

   if response.status_code != 200:
      print(f"HTTP Error getting plotting info for {label} layer {layer_id}: {response.status_code}")
      return None

   data = response.json()
   if "error" in data:
      print(f"ArcGIS Error getting plotting info for {label} layer {layer_id}: {data['error']}")
      return None

   return {
      "layerId": layer_id,
      "layerName": data.get("name", label),
      "geometryType": data.get("geometryType"),
      "drawingInfo": data.get("drawingInfo", {}),
      "renderer": data.get("drawingInfo", {}).get("renderer", {}),
      "labelingInfo": data.get("drawingInfo", {}).get("labelingInfo", []),
      "typeIdField": data.get("typeIdField"),
      "types": data.get("types", []),
      "fields": data.get("fields", []),
      "displayField": data.get("displayField"),
   }

def fetch_layer_gdf(layer_id, label, start_date, end_date, start_time, end_time):
   url = f"https://services.dat.noaa.gov/arcgis/rest/services/nws_damageassessmenttoolkit/DamageViewer/FeatureServer/{layer_id}/query"

   max_records = 2000
   params = {
      "where": f"stormdate >= timestamp '{start_date} {start_time}' AND stormdate <= timestamp '{end_date} {end_time}'",
      "outFields": "*",
      "f": "geojson",
      "returnGeometry": "true",
      "orderByFields": "stormdate ASC"}  # Force chronological order so the cut-off is obvious

   print(f"Requesting {label} from NOAA (layer {layer_id}) from {start_date} {start_time} to {end_date} {end_time}...")
   all_features = []
   offset = 0
   batch_num = 1

   while True:
      request_params = params.copy()
      request_params["resultOffset"] = offset
      request_params["resultRecordCount"] = max_records

      print(f"Requesting {label} batch {batch_num} (offset={offset})...")
      response = requests.get(url, params=request_params)

      if response.status_code != 200:
         print(f"HTTP Error for {label} layer {layer_id}: {response.status_code}: {response.text}")
         return None

      data = response.json()
      if "error" in data:
         print(f"ArcGIS Error for {label} layer {layer_id}: {data['error']}")
         return None

      features = data.get("features", [])
      if len(features) == 0:
         break

      all_features.extend(features)
      print(f"Downloaded {len(features)} {label} features in batch {batch_num} (total: {len(all_features)}).")

      if len(features) < max_records:
         break

      print(f"Hit 2,000 record batch limit for {label}; requesting next batch automatically...")
      offset += len(features)
      batch_num += 1

   if len(all_features) == 0:
      print(f"No {label} records found for that date range.")
      return None

   gdf = gpd.GeoDataFrame.from_features(all_features)
   gdf.set_crs(epsg=4326, inplace=True)

   # Convert ArcGIS millisecond epoch timestamps to readable datetimes
   if 'stormdate' in gdf.columns:
      gdf['stormdate_readable'] = pd.to_datetime(gdf['stormdate'], unit='ms')

      first_record = gdf['stormdate_readable'].min()
      last_record = gdf['stormdate_readable'].max()

      print(f"\n--- {label.upper()} DATA RANGE INFO ---")
      print(f"Earliest record: {first_record}")
      print(f"Latest record:   {last_record}")
      print(f"--------------------------------\n")

   return gdf

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Download DAT damage assessment data for a date range.")
   parser.add_argument("startDate", type=str, nargs="?", default=None, help="Start date (YYYY-MM-DD). Not required when -years is used.")
   parser.add_argument("endDate",   type=str, nargs="?", default=None, help="End date (YYYY-MM-DD). Not required when -years is used.")
   parser.add_argument("outputDir", type=str, nargs=1, help="Output directory where the output files will be saved.")
   parser.add_argument("-st", metavar="startTime", type=str, default="00:00:00", help="Start time (HH:MM:SS). Default: 00:00:00")
   parser.add_argument("-et", metavar="endTime",   type=str, default="23:59:59", help="End time (HH:MM:SS). Default: 23:59:59")
   parser.add_argument("-yrs", metavar="year", type=int, nargs="+", dest="years", help="One or more years to download (e.g. -yrs 2023 2024 2025). Each year is run separately in its own subfolder.")
   parser.add_argument("-yrng", metavar=("start", "end"), type=int, nargs=2, help="Inclusive range of years to download (e.g. -yrng 2020 2025). Each year is run separately in its own subfolder.")
   parser.add_argument("-csv", action="store_true", help="Create CSV output files.")
   parser.add_argument("-shp", action="store_true", help="Create Shapefile output files.")
   parser.add_argument("-kml", action="store_true", help="Create KML output files.")
   parser.add_argument("-kmz", action="store_true", help="Create KMZ output files.")
   parser.add_argument("-skip", action="store_true", help="Skip fetching image URLs for points (faster).")
   parser.add_argument("-pnts", action="store_true", help="Create point files.")
   parser.add_argument("-pths", action="store_true", help="Create path files.")
   parser.add_argument("-poly", action="store_true", help="Create polygon files.")
   args = parser.parse_args(argv[1:])

   # Validate: must have either -yrs/-yrng or both positional dates
   if args.years is None and args.yrng is None and (args.startDate is None or args.endDate is None):
      parser.error("Provide startDate and endDate, or use -yrs year [year ...] or -yrng start end.")

   # Match the filetype-style behavior: if nothing is selected, export all three.
   if not args.pnts and not args.pths and not args.poly:
      write_points = True
      write_lines = True
      write_polygons = True
   else:
      write_points = args.pnts
      write_lines = args.pths
      write_polygons = args.poly

   # Keep existing behavior unless any explicit output format is requested
   if args.csv or args.shp or args.kml or args.kmz:
      write_csv = args.csv
      write_shp = args.shp
      write_kml = args.kml
      write_kmz = args.kmz
   else:
      print("No output format specified; defaulting to CSV and Shapefile output.")
      write_csv = True
      write_shp = True
      write_kml = False
      write_kmz = False

   # Check if the directory exists
   if not path.exists(args.outputDir[0]):
      create_dir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.outputDir[0])).strip().lower()
      if create_dir == 'y':
         try:
            makedirs(args.outputDir[0])
            print("Directory {} created successfully.".format(args.outputDir[0]))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()

   yearsList = list(args.years or [])
   if args.yrng:
      start, end = args.yrng
      if start > end:
         start, end = end, start
      yearsList += list(range(start, end + 1))

   if yearsList:
      years = sorted(set(yearsList))
      print("Running for {} year(s): {}".format(len(years), ", ".join(str(y) for y in years)))

      for year in years:
         startDate = f"{year}-01-01"
         endDate   = f"{year}-12-31"
         outDir = path.join(args.outputDir[0], str(year))
         if not path.exists(outDir):
            makedirs(outDir)
         print(f"\n{'='*60}\nYear {year}: {startDate} → {endDate}\n{'='*60}")
         main(startDate, endDate, outDir, args.st, args.et, write_csv, write_shp, write_kml, write_kmz, args.skip, write_points, write_lines, write_polygons)
   else:
      main(args.startDate, args.endDate, args.outputDir[0], args.st, args.et, write_csv, write_shp, write_kml, write_kmz, args.skip, write_points, write_lines, write_polygons)