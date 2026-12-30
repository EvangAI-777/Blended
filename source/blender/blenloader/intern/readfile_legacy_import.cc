/* SPDX-FileCopyrightText: 2026 CHJ 3 Productions LLC
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup blenloader
 *
 * Import of the data-block types that Blender has and Blended doesn't.
 *
 * - Lattices, masks and light probes live somewhere else in Blended: in the modifier, in the
 *   compositor node, and in a light. They are read as in Blender (see `read_legacy_libblock`),
 *   linked, and moved to their new home here, whatever version the file has.
 * - Everything else is left out.
 *
 * Both are listed in a text, so that nothing disappears silently (BLENDED.md, 0.9.x).
 */

#include "fmt/format.h"

#include "MEM_guardedalloc.h"

#include <array>
#include <string>

#include "BLI_function_ref.hh"
#include "BLI_listbase.h"
#include "BLI_map.hh"
#include "BLI_math_matrix.h"
#include "BLI_math_vector.h"
#include "BLI_path_utils.hh"
#include "BLI_set.hh"
#include "BLI_string.h"
#include "BLI_string_ref.hh"
#include "BLI_string_utf8.h"

#include "DNA_action_types.h"
#include "DNA_dynamicpaint_types.h"
#include "DNA_key_types.h"
#include "DNA_lattice_types.h"
#include "DNA_light_types.h"
#include "DNA_lightprobe_types.h"
#include "DNA_mask_types.h"
#include "DNA_mesh_types.h"
#include "DNA_modifier_types.h"
#include "DNA_node_types.h"
#include "DNA_object_force_types.h"
#include "DNA_object_types.h"
#include "DNA_scene_types.h"
#include "DNA_sequence_types.h"
#include "DNA_text_types.h"

#include "BKE_idtype.hh"
#include "BKE_key.hh"
#include "BKE_lattice.hh"
#include "BKE_lib_id.hh"
#include "BKE_lib_query.hh"
#include "BKE_library.hh"
#include "BKE_lightprobe.h"
#include "BKE_main.hh"
#include "BKE_mask.hh"
#include "BKE_modifier.hh"
#include "BKE_node.hh"
#include "BKE_node_legacy_types.hh"
#include "BKE_node_runtime.hh"
#include "BKE_object.hh"
#include "BKE_report.hh"
#include "BKE_text.h"

#include "NOD_defaults.hh"

#include "SEQ_iterator.hh"

#include "BLO_read_write.hh"
#include "BLO_readfile.hh"

#include "readfile.hh"

namespace blender {

/* -------------------------------------------------------------------- */
/** \name The import list
 * \{ */

bool blo_legacy_import_is_read(const short id_code)
{
  return ELEM(id_code, ID_LT, ID_MSK, ID_LP);
}

std::array<ListBaseT<ID> *, 3> blo_legacy_import_lists(Main &bmain)
{
  return {which_libbase(&bmain, ID_LT), which_libbase(&bmain, ID_MSK), which_libbase(&bmain, ID_LP)};
}

/** Names of all types that a file can have and Blended doesn't, also of those that are gone. */
static std::string legacy_type_name(const char *id_name)
{
  if (const DeregisteredIDType *type = BKE_idtype_deregistered_get(GS(id_name))) {
    return type->name;
  }
  switch (int(GS(id_name))) {
    case MAKE_ID2('M', 'B'):
      return "MetaBall";
    case MAKE_ID2('S', 'K'):
      return "Speaker";
    case MAKE_ID2('P', 'C'):
      return "PaintCurve";
    case MAKE_ID2('C', 'F'):
      return "CacheFile";
    case MAKE_ID2('I', 'P'):
      return "Ipo (animation from before 2.50)";
    case MAKE_ID2('S', 'I'):
      return "Simulation";
    default:
      return std::string("Type ") + id_name[0] + id_name[1];
  }
}

void blo_legacy_import_left_out(BlendFileReadReport *reports, const char *id_name, const Library *lib)
{
  if (reports == nullptr || id_name == nullptr) {
    return;
  }
  /* The interface isn't project data in Blended, and nobody misses it. */
  if (ELEM(GS(id_name), ID_SCR_LEGACY, ID_SCRN, ID_WM_LEGACY, ID_WS_LEGACY)) {
    return;
  }
  std::string name = id_name + 2;
  if (lib) {
    name += fmt::format(" (from {})", BLI_path_basename(lib->filepath));
  }
  reports->import_left_out.add({legacy_type_name(id_name), name});
}

void blo_legacy_import_animation_left_out(BlendFileReadReport *reports, const ID &id)
{
  reports->import_left_out.add(
      {"Animation", fmt::format("of the {} {}", legacy_type_name(id.name), id.name + 2)});
}

void BLO_import_object_emptied(BlendFileReadReport *reports, const Object &object, const short type)
{
  const char *type_name = nullptr;
  switch (type) {
    case OB_FONT:
      type_name = "text";
      break;
    case OB_CURVES_LEGACY:
      type_name = "curve";
      break;
    case OB_SURF:
      type_name = "surface";
      break;
    case 5: /* OB_MBALL, gone since Blended 0.4.0. */
      type_name = "metaball";
      break;
    case 12: /* OB_SPEAKER, gone since Blended 0.4.0. */
      type_name = "speaker";
      break;
    case OB_LATTICE:
      type_name = "lattice";
      break;
    case OB_LIGHTPROBE:
      type_name = "light probe";
      break;
    default:
      return;
  }
  reports->import_emptied.add(
      object.id.lib ?
          fmt::format("{}: was a {} (from {})", object.id.name + 2, type_name, BLI_path_basename(object.id.lib->filepath)) :
          fmt::format("{}: was a {}", object.id.name + 2, type_name));
}

void blo_legacy_import_report(BlendFileReadReport *reports)
{
  if (reports == nullptr || reports->import_left_out.is_empty()) {
    return;
  }
  VectorSet<std::string> types;
  for (const auto &[type, unused_name] : reports->import_left_out) {
    types.add(type);
  }
  const std::string message = fmt::format("{} data-block(s) left out, Blended doesn't have: {}",
                                          reports->import_left_out.size(),
                                          fmt::join(types, ", "));
  BLO_reportf_wrap(reports, RPT_WARNING, "%s", message.c_str());
  reports->import_left_out.clear();
}

void blo_legacy_import_write_list(Main *bmain, BlendFileReadReport *reports)
{
  if (reports == nullptr || reports->is_startup ||
      (reports->import_left_out.is_empty() && reports->import_emptied.is_empty() &&
       reports->import_moved.is_empty()))
  {
    return;
  }

  std::string list = "What Blended changed when it opened this file. The file itself is unchanged.\n";
  if (!reports->import_emptied.is_empty()) {
    list += "\nObjects that are Empties now:\n";
    for (const std::string &line : reports->import_emptied) {
      list += "  " + line + "\n";
    }
  }
  if (!reports->import_moved.is_empty()) {
    list += "\nKept in another place, or changed:\n";
    for (const std::string &line : reports->import_moved) {
      list += "  " + line + "\n";
    }
  }
  if (!reports->import_left_out.is_empty()) {
    list += "\nLeft out, because Blended doesn't have this kind of data:\n";
    Set<std::string> done;
    for (const auto &[type, unused_name] : reports->import_left_out) {
      if (!done.add(type)) {
        continue;
      }
      std::string names;
      int count = 0;
      for (const auto &[other_type, name] : reports->import_left_out) {
        if (other_type == type) {
          names += "    " + name + "\n";
          count++;
        }
      }
      list += fmt::format("  {} ({}):\n{}", type, count, names);
    }
  }

  /* Data from a library is imported every time the project is opened. The same list once is enough. */
  for (Text &text : bmain->texts) {
    if (STRPREFIX(text.id.name + 2, "Blended Import Manifest")) {
      size_t size;
      char *content = txt_to_buf(&text, &size);
      const bool is_same = content && StringRef(content, int64_t(size)) == list;
      MEM_SAFE_DELETE(content);
      if (is_same) {
        return;
      }
    }
  }

  Text *text = BKE_text_add(bmain, "Blended Import Manifest");
  BKE_text_write(text, list.c_str(), int(list.size()));
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name Moving data to its home in Blended
 * \{ */

namespace {

struct LegacyImport {
  Main *bmain;
  BlendFileReadReport *reports;
  /** What was read from the file, and gets freed at the end. */
  Set<ID *> legacy;
  /** The part of it that has a new home. */
  Set<const ID *> used;
  /** Shape keys whose owner is gone. */
  Set<ID *> keys;
  Map<const LightProbe *, Light *> lights;

  bool has(const ID *id) const
  {
    return id != nullptr && legacy.contains(const_cast<ID *>(id));
  }
};

}  // namespace

static const char *id_label(const ID &id)
{
  return id.name + 2;
}

/** When linking, the Main also has what's in use in the open project, and that stays as it is. */
static bool is_just_read(const ID &id)
{
  return id.runtime && id.runtime->readfile_data;
}

/**
 * Where the object is in the world. Nothing is evaluated while a file is read, so this only knows
 * the object's own transform and its parents, and no constraints or drivers.
 */
static void legacy_object_to_world(const Object &ob, float r_mat[4][4], const int depth = 0)
{
  float local[4][4];
  BKE_object_to_mat4(&ob, local);
  if (ob.parent == nullptr || depth > 100) {
    copy_m4_m4(r_mat, local);
    return;
  }
  float parent[4][4];
  legacy_object_to_world(*ob.parent, parent, depth + 1);
  if ((ob.partype & PARTYPE) == PARBONE && ob.parent->pose) {
    for (const bPoseChannel &pchan : ob.parent->pose->chanbase) {
      if (STREQ(pchan.name, ob.parsubstr)) {
        /* The end of the bone is where its children are. */
        float bone[4][4];
        copy_m4_m4(bone, pchan.pose_mat);
        copy_v3_v3(bone[3], pchan.pose_tail);
        mul_m4_m4m4(parent, parent, bone);
        break;
      }
    }
  }
  float parent_inv[4][4];
  mul_m4_m4m4(parent_inv, parent, ob.parentinv);
  mul_m4_m4m4(r_mat, parent_inv, local);
}

static void lattice_into_modifier(LegacyImport &import,
                                  Object &ob,
                                  LatticeModifierData &lmd,
                                  const Object &lattice_ob)
{
  const Lattice *lattice = id_cast<const Lattice *>(lattice_ob.data);
  if (lmd.lattice) {
    BKE_lattice_free_modifier(lmd.lattice);
  }
  lmd.lattice = BKE_lattice_copy_modifier(lattice);
  import.used.add(&lattice->id);

  /* The same matrix that Blender uses to go from the object to the lattice. */
  float object_mat[4][4], lattice_mat[4][4];
  legacy_object_to_world(ob, object_mat);
  legacy_object_to_world(lattice_ob, lattice_mat);
  invert_m4(lattice_mat);
  mul_m4_m4m4(lmd.object_to_lattice, lattice_mat, object_mat);

  import.reports->import_moved.add(
      fmt::format("Lattice {}: is in the modifier \"{}\" of {} now, and doesn't follow the object {} "
                  "any more",
                  id_label(lattice->id),
                  lmd.modifier.name,
                  id_label(ob.id),
                  id_label(lattice_ob.id)));
}

static void import_object_modifiers(LegacyImport &import, Object &ob)
{
  /* An object with a lattice as its parent can be deformed by it, without a modifier. */
  if (ob.parent && ob.parent->type == OB_LATTICE && import.has(ob.parent->data) &&
      (ob.partype & PARTYPE) == PARSKEL)
  {
    if (BKE_object_support_modifier_type_check(&ob, eModifierType_Lattice)) {
      ModifierData *md = BKE_modifier_new(eModifierType_Lattice);
      BLI_addhead(&ob.modifiers, md);
      BKE_modifier_unique_name(&ob.modifiers, md);
      BKE_modifiers_persistent_uid_init(ob, *md);
      lattice_into_modifier(
          import, ob, *reinterpret_cast<LatticeModifierData *>(md), *ob.parent);
    }
    ob.partype = (ob.partype & ~PARTYPE) | PAROBJECT;
  }

  for (ModifierData &md : ob.modifiers) {
    if (md.type == eModifierType_Lattice) {
      LatticeModifierData &lmd = reinterpret_cast<LatticeModifierData &>(md);
      if (lmd.object && lmd.object->type == OB_LATTICE && !import.has(lmd.object->data)) {
        /* A lattice of the open project, that this file was linked into. */
        continue;
      }
      if (lmd.object && lmd.object->type == OB_LATTICE) {
        lattice_into_modifier(import, ob, lmd, *lmd.object);
      }
      else if (lmd.lattice == nullptr) {
        /* No lattice was set, or it isn't there any more. An unchanged one deforms nothing. */
        lmd.lattice = BKE_lattice_new_modifier("Lattice");
        unit_m4(lmd.object_to_lattice);
        if (lmd.object) {
          import.reports->import_moved.add(
              fmt::format("Modifier \"{}\" of {}: its lattice {} isn't in the file",
                          md.name,
                          id_label(ob.id),
                          id_label(lmd.object->id)));
        }
      }
      lmd.object = nullptr;
    }
    else if (md.type == eModifierType_GreasePencilLattice) {
      GreasePencilLatticeModifierData &lmd = reinterpret_cast<GreasePencilLatticeModifierData &>(md);
      if (lmd.object && lmd.object->type == OB_LATTICE && import.has(lmd.object->data)) {
        import.reports->import_moved.add(fmt::format(
            "Modifier \"{}\" of {}: has no lattice any more, Grease Pencil can't keep one",
            md.name,
            id_label(ob.id)));
        lmd.object = nullptr;
      }
    }
  }
}

/** One light for each light probe, also when several objects share it. */
static Light *light_from_probe(LegacyImport &import, const LightProbe &probe)
{
  return import.lights.lookup_or_add_cb(&probe, [&]() {
    Light *la = BKE_id_new_in_lib<Light>(import.bmain, probe.id.lib, id_label(probe.id));
    nodes::node_tree_shader_default(nullptr, import.bmain, &la->id);
    if (ID_IS_LINKED(&la->id)) {
      la->id.tag |= ID_TAG_INDIRECT;
    }
    BKE_lightprobe_type_apply_to_light(la, probe.type);
    la->probe_flag = probe.flag;
    la->probe_attenuation_type = probe.attenuation_type;
    la->probe_parallax_type = probe.parallax_type;
    la->probe_grid_flag = probe.grid_flag;
    la->probe_distinf = probe.distinf;
    la->probe_distpar = probe.distpar;
    la->probe_falloff = probe.falloff;
    la->probe_clipsta = probe.clipsta;
    la->probe_clipend = probe.clipend;
    la->probe_vis_bias = probe.vis_bias;
    la->probe_vis_bleedbias = probe.vis_bleedbias;
    la->probe_vis_blur = probe.vis_blur;
    la->probe_intensity = probe.intensity;
    la->probe_grid_resolution_x = probe.grid_resolution_x;
    la->probe_grid_resolution_y = probe.grid_resolution_y;
    la->probe_grid_resolution_z = probe.grid_resolution_z;
    la->probe_grid_bake_samples = probe.grid_bake_samples;
    la->probe_grid_surface_bias = probe.grid_surface_bias;
    la->probe_grid_escape_bias = probe.grid_escape_bias;
    la->probe_grid_normal_bias = probe.grid_normal_bias;
    la->probe_grid_view_bias = probe.grid_view_bias;
    la->probe_grid_facing_bias = probe.grid_facing_bias;
    la->probe_grid_validity_threshold = probe.grid_validity_threshold;
    la->probe_grid_dilation_threshold = probe.grid_dilation_threshold;
    la->probe_grid_dilation_radius = probe.grid_dilation_radius;
    la->probe_grid_clamp_direct = probe.grid_clamp_direct;
    la->probe_grid_clamp_indirect = probe.grid_clamp_indirect;
    la->probe_grid_surfel_density = probe.grid_surfel_density;
    la->probe_visibility_grp = probe.visibility_grp;
    la->probe_data_display_size = probe.data_display_size;
    import.used.add(&probe.id);
    import.reports->import_moved.add(
        fmt::format("Light probe {}: is a light now", id_label(probe.id)));
    return la;
  });
}

/** What only does something with a texture, and has no choice for it in the interface any more. */
static void import_texture_settings(LegacyImport &import, Object &ob)
{
  if (ob.pd && ob.pd->forcefield == PFIELD_TEXTURE) {
    ob.pd->forcefield = PFIELD_NULL;
    import.reports->import_moved.add(
        fmt::format("Force field of {}: is off now, it came from a texture", id_label(ob.id)));
  }
  for (ModifierData &md : ob.modifiers) {
    if (md.type != eModifierType_DynamicPaint) {
      continue;
    }
    DynamicPaintModifierData &pmd = reinterpret_cast<DynamicPaintModifierData &>(md);
    if (pmd.canvas == nullptr) {
      continue;
    }
    for (DynamicPaintSurface &surface : pmd.canvas->surfaces) {
      if (surface.init_color_type == MOD_DPAINT_INITIAL_TEXTURE) {
        surface.init_color_type = MOD_DPAINT_INITIAL_NONE;
        import.reports->import_moved.add(
            fmt::format("Dynamic Paint surface \"{}\" of {}: starts empty now, without its texture",
                        surface.name,
                        id_label(ob.id)));
      }
    }
  }
}

static void import_objects(LegacyImport &import)
{
  /* Modifiers first: they look at the lattice objects, which are Empties after this. */
  for (Object &ob : import.bmain->objects) {
    if (is_just_read(ob.id)) {
      import_object_modifiers(import, ob);
    }
  }
  for (Object &ob : import.bmain->objects) {
    if (!is_just_read(ob.id)) {
      continue;
    }
    import_texture_settings(import, ob);
    if (!import.has(ob.data)) {
      continue;
    }
    if (ob.type == OB_LIGHTPROBE) {
      ob.data = &light_from_probe(import, *id_cast<const LightProbe *>(ob.data))->id;
      ob.type = OB_LAMP;
      continue;
    }
    if (ob.type == OB_LATTICE) {
      BLO_import_object_emptied(import.reports, ob, ob.type);
    }
    ob.type = OB_EMPTY;
    ob.data = nullptr;
    ob.empty_drawtype = OB_PLAINAXES;
  }
}

static void import_masks(LegacyImport &import)
{
  FOREACH_NODETREE_BEGIN (import.bmain, ntree, id_owner) {
    if (ntree->type != NTREE_COMPOSIT || !is_just_read(*id_owner)) {
      continue;
    }
    bool changed = false;
    for (bNode &node : ntree->nodes) {
      if (node.type_legacy != CMP_NODE_MASK || (node.id == nullptr && node.storage != nullptr)) {
        continue;
      }
      if (node.storage) {
        MEM_delete_void(node.storage);
      }
      NodeCompositeMask *data = MEM_new<NodeCompositeMask>(__func__);
      node.storage = data;
      changed = true;
      if (!import.has(node.id)) {
        data->mask = BKE_mask_new_nodetree("Mask");
        node.id = nullptr;
        continue;
      }
      const Mask *mask = id_cast<const Mask *>(node.id);
      data->mask = BKE_mask_copy_nodetree(mask);
      data->sfra = mask->sfra;
      data->efra = mask->efra;
      data->flag = mask->flag;
      data->masklay_act = mask->masklay_act;
      STRNCPY_UTF8(data->name, id_label(mask->id));
      node.id = nullptr;
      import.used.add(&mask->id);

      /* A mask in a node isn't a data-block, so nobody would tell it when a clip is deleted. */
      bool had_parent = false;
      for (MaskLayer &layer : data->mask->masklayers) {
        for (MaskSpline &spline : layer.splines) {
          had_parent |= spline.parent.id != nullptr;
          spline.parent.id = nullptr;
          for (int i = 0; i < spline.tot_point; i++) {
            had_parent |= spline.points[i].parent.id != nullptr;
            spline.points[i].parent.id = nullptr;
          }
        }
      }
      import.reports->import_moved.add(
          fmt::format("Mask {}: is in the compositor node \"{}\" of {} now{}",
                      id_label(mask->id),
                      node.name,
                      id_label(*id_owner),
                      had_parent ? ", and doesn't follow motion tracking any more" : ""));
    }
    if (changed) {
      /* Without the storage it was taken for an unknown node. */
      bke::node_tree_set_type(*ntree);
    }
  }
  FOREACH_NODETREE_END;

  for (Scene &scene : import.bmain->scenes) {
    if (scene.ed == nullptr) {
      continue;
    }
    seq::foreach_strip(&scene.ed->seqbase, [&](Strip *strip) -> bool {
      if (import.has(id_cast<ID *>(strip->mask))) {
        import.reports->import_moved.add(
            fmt::format("Strip \"{}\" of {}: has no mask any more", strip->name + 2, id_label(scene.id)));
        strip->mask = nullptr;
      }
      for (StripModifierData &smd : strip->modifiers) {
        if (import.has(id_cast<ID *>(smd.mask_id))) {
          import.reports->import_moved.add(
              fmt::format("Modifier \"{}\" of the strip \"{}\" of {}: has no mask any more",
                          smd.name,
                          strip->name + 2,
                          id_label(scene.id)));
          smd.mask_id = nullptr;
        }
      }
      return true;
    });
  }
}

/** Shape keys of a lattice, curve or text that isn't in the project. */
static void import_shape_keys(LegacyImport &import)
{
  for (Key &key : import.bmain->shapekeys) {
    if (!is_just_read(key.id)) {
      continue;
    }
    if (key.from == nullptr || import.has(key.from)) {
      import.keys.add(&key.id);
    }
  }
  if (import.keys.is_empty()) {
    return;
  }
  /* A mesh that has the key is still its owner. #BLO_main_validate_shapekeys repairs that. */
  for (Mesh &mesh : import.bmain->meshes) {
    if (mesh.key) {
      import.keys.remove(&mesh.key->id);
    }
  }
  for (const ID *key : import.keys) {
    const ID *from = id_cast<const Key *>(key)->from;
    import.reports->import_left_out.add(
        {"Shape Key",
         from ? fmt::format("{} (of {})", id_label(*key), id_label(*from)) : id_label(*key)});
  }
}

static int forget_legacy_cb(LibraryIDLinkCallbackData *cb_data)
{
  const LegacyImport &import = *static_cast<const LegacyImport *>(cb_data->user_data);
  ID *id = *cb_data->id_pointer;
  if (id != nullptr && (import.legacy.contains(id) || import.keys.contains(id))) {
    *cb_data->id_pointer = nullptr;
  }
  return IDWALK_RET_NOP;
}

void blo_legacy_import_convert(Main *bmain,
                               BlendFileReadReport *reports,
                               const FunctionRef<void(const ID *id)> forget)
{
  LegacyImport import{};
  import.bmain = bmain;
  import.reports = reports;

  for (ListBaseT<ID> *list : blo_legacy_import_lists(*bmain)) {
    for (ID &id : list->items_mutable()) {
      if (is_just_read(id)) {
        BLI_remlink(list, &id);
        import.legacy.add(&id);
      }
    }
  }

  import_objects(import);
  import_masks(import);
  import_shape_keys(import);

  for (const ID *id : import.legacy) {
    if (!import.used.contains(id)) {
      blo_legacy_import_left_out(reports, id->name, id->lib);
    }
  }

  if (import.legacy.is_empty() && import.keys.is_empty()) {
    return;
  }

  /* Anything else can point to them, too: custom properties, drivers. */
  ID *id_iter;
  FOREACH_MAIN_ID_BEGIN (bmain, id_iter) {
    BKE_library_foreach_ID_link(bmain,
                                id_iter,
                                forget_legacy_cb,
                                &import,
                                IDWALK_NO_ORIG_POINTERS_ACCESS | IDWALK_INCLUDE_UI |
                                    IDWALK_DO_DEPRECATED_POINTERS);
  }
  FOREACH_MAIN_ID_END;

  for (ID *key : import.keys) {
    forget(key);
    BLO_readfile_id_runtime_data_free(*key);
    BKE_id_free(bmain, key);
  }
  for (ID *id : import.legacy) {
    forget(id);
    BLO_readfile_id_runtime_data_free(*id);
    BKE_libblock_free_datablock(id, 0);
    BKE_libblock_free_data(id, false);
    MEM_delete(id);
  }
}

/** \} */

}  // namespace blender
