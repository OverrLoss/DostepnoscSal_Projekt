// Web-only helper dla wymuszonego przeładowania SPA.
// ignore_for_file: deprecated_member_use, avoid_web_libraries_in_flutter
import 'dart:html' as html;

void reloadApp() => html.window.location.reload();
