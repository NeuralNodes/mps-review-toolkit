// MPS console export script — runs INSIDE the MPS process via the console.
// Renders every root of the selected aspects to PLAIN TEXT (editor projection)
// via HeadlessEditorComponent and writes a grep-able corpus + manifest.json.
//
// Insert via: mps_mcp_parse_java_and_insert (featureKind STATEMENTS, insert.mode console)
// Run via:    mps_mcp_run_console_command  → read EXPORT_DONE in idea.log / console.
//
// Configurable via the constants below (SCOPE_MODULES, ASPECTS, OUT_DIR).
// Note: console Java accepts NO import/package; use fully-qualified names.
// SModel.getModelName() returns String (not SModelName!) — compare directly.
// Project-independent: the repository is obtained via IntelliJ ProjectManager + MPS ProjectHelper
// (no project-specific classes needed).

org.jetbrains.mps.openapi.module.SRepository repo = jetbrains.mps.ide.project.ProjectHelper.getProjectRepository(com.intellij.openapi.project.ProjectManager.getInstance().getOpenProjects()[0]);
// REQUIRED per run: set OUT_DIR to the absolute corpus directory, e.g.
//   <TOOLKIT_DIR>/cache/<PROJECT_NAME>/export   (TOOLKIT_DIR = where the toolkit lives).
java.nio.file.Path OUT_DIR = java.nio.file.Paths.get("/home/friso/werk/mps-review-toolkit/cache/Alef-test/export");
String[] SCOPE_MODULES = {};
String[] ASPECTS = {"behavior", "typesystem", "constraints", "structure", "generator", "intentions", "actions", "plugin", "translator", "dataFlow", "feedback", "migration", "enumMigration", "linguistics", "projecthygiene", "findUsages"};
int files = 0;
int errors = 0;
StringBuilder manifest = new StringBuilder();
manifest.append("[");
boolean first = true;
for (org.jetbrains.mps.openapi.module.SModule m : repo.getModules()) {
  if (m.isReadOnly()) continue;
  String modName = m.getModuleName();
  boolean inScope = SCOPE_MODULES.length == 0;
  for (String s : SCOPE_MODULES) { if (s.equals(modName)) inScope = true; }
  if (!inScope) continue;
  for (org.jetbrains.mps.openapi.model.SModel md : m.getModels()) {
    String modelName = md.getModelName();
    boolean want = false;
    for (String a : ASPECTS) { if (modelName.endsWith("." + a) || modelName.contains("." + a + "@") || modelName.contains("@" + a)) want = true; }
    if (!want) continue;
    int idx = 0;
    for (org.jetbrains.mps.openapi.model.SNode root : md.getRootNodes()) {
      idx++;
      try {
        jetbrains.mps.editor.runtime.HeadlessEditorComponent hec = new jetbrains.mps.editor.runtime.HeadlessEditorComponent(root, repo);
        String text = hec.getRootCell().renderText().getText();
        String rname = root.getPresentation();
        if (rname == null || rname.isEmpty()) rname = root.getName();
        if (rname == null || rname.isEmpty()) rname = root.getConcept().getName() + "_" + idx;
        String safe = rname.replaceAll("[^A-Za-z0-9_.-]", "_");
        java.nio.file.Path dir = OUT_DIR.resolve(modName).resolve(modelName);
        java.nio.file.Files.createDirectories(dir);
        java.nio.file.Path f = dir.resolve(safe + ".txt");
        java.nio.file.Files.write(f, text.getBytes(java.nio.charset.StandardCharsets.UTF_8));
        String ref = root.getReference().toString();
        String concept = root.getConcept().getName();
        if (!first) manifest.append(",");
        first = false;
        manifest.append("{\"file\":\"").append(OUT_DIR.relativize(f).toString())
          .append("\",\"ref\":\"").append(ref)
          .append("\",\"concept\":\"").append(concept)
          .append("\",\"module\":\"").append(modName)
          .append("\",\"model\":\"").append(modelName)
          .append("\",\"name\":\"").append(rname.replace("\"", "'")).append("\"}");
        files++;
      } catch (Throwable t) {
        errors++;
        System.out.println("EXPORT_ERR " + modelName + " root#" + idx + ": " + t);
      }
    }
  }
}
manifest.append("]");
java.nio.file.Files.createDirectories(OUT_DIR);
java.nio.file.Files.write(OUT_DIR.resolve("manifest.json"), manifest.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));
System.out.println("EXPORT_DONE files=" + files + " errors=" + errors + " out=" + OUT_DIR);
