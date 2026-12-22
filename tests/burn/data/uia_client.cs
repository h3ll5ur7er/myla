// A UI Automation client on Windows itself (MYLA-1591), for
// tests/burn/test_window_uia.py: .NET's System.Windows.Automation, compiled
// by Windows PowerShell's Add-Type, on the window of uia_window.my. Prints
// the control view, what the patterns say, then the events heard while it
// operates the window; the program under test prints what reached it.
using System;
using System.Collections.Generic;
using System.Threading;
using System.Windows.Automation;

public static class UiaClient {
    static readonly object gate = new object();
    static readonly List<string> heard = new List<string>();

    static string Kind(AutomationElement e) {
        return e.Current.ControlType.ProgrammaticName.Replace("ControlType.", "");
    }

    static string Line(AutomationElement e) {
        var s = Kind(e) + " \"" + e.Current.Name + "\"";
        object p;
        if (!e.Current.IsEnabled) s += " disabled";
        if (e.Current.IsPassword) s += " password";
        if (e.Current.AutomationId != "") s += " id=" + e.Current.AutomationId;
        if (e.TryGetCurrentPattern(InvokePattern.Pattern, out p)) s += " invoke";
        if (e.TryGetCurrentPattern(TogglePattern.Pattern, out p)) s += " toggle=" + ((TogglePattern)p).Current.ToggleState;
        if (e.TryGetCurrentPattern(RangeValuePattern.Pattern, out p)) s += " range=" + ((RangeValuePattern)p).Current.Value.ToString(System.Globalization.CultureInfo.InvariantCulture);
        if (e.TryGetCurrentPattern(ExpandCollapsePattern.Pattern, out p)) s += " expand=" + ((ExpandCollapsePattern)p).Current.ExpandCollapseState;
        if (e.TryGetCurrentPattern(SelectionItemPattern.Pattern, out p)) s += " selected=" + ((SelectionItemPattern)p).Current.IsSelected;
        return s;
    }

    static void Walk(AutomationElement e, int depth) {
        Console.WriteLine(new string(' ', 2 * depth) + Line(e));
        for (var k = TreeWalker.ControlViewWalker.GetFirstChild(e); k != null; k = TreeWalker.ControlViewWalker.GetNextSibling(k)) {
            // (the title bar and its buttons are Windows' own)
            if (depth == 0 && Kind(k) == "TitleBar") continue;
            Walk(k, depth + 1);
        }
    }

    static AutomationElement Find(AutomationElement root, string name, ControlType kind) {
        var e = root.FindFirst(TreeScope.Descendants, new AndCondition(
            new PropertyCondition(AutomationElement.NameProperty, name), new PropertyCondition(AutomationElement.ControlTypeProperty, kind)));
        if (e == null) throw new Exception("no " + name);
        return e;
    }

    static void Hear(string what, object sender) {
        string name = "?";
        try { name = ((AutomationElement)sender).Current.Name; } catch (Exception) {}
        lock (gate) heard.Add(what + " " + name);
    }

    // An event heard, waited for up to ten seconds.
    static void Expect(string what) {
        for (int i = 0; i < 100; i++) {
            lock (gate) if (heard.Contains(what)) { Console.WriteLine("heard " + what); return; }
            Thread.Sleep(100);
        }
        lock (gate) Console.WriteLine("not heard: " + what + "; heard: " + string.Join(", ", heard));
    }

    public static void Run(long hwnd) {
        var root = AutomationElement.FromHandle(new IntPtr(hwnd));
        Walk(root, 0);
        Automation.AddAutomationFocusChangedEventHandler((s, e) => Hear("focus", s));
        Automation.AddAutomationPropertyChangedEventHandler(root, TreeScope.Subtree, (s, e) => Hear(e.Property.ProgrammaticName, s),
            AutomationElement.NameProperty, TogglePattern.ToggleStateProperty, ValuePattern.ValueProperty, RangeValuePattern.ValueProperty);
        Automation.AddAutomationEventHandler(SelectionItemPattern.ElementSelectedEvent, root, TreeScope.Subtree, (s, e) => Hear("selected", s));
        Automation.AddStructureChangedEventHandler(root, TreeScope.Subtree, (s, e) => Hear("structure", s));
        ((InvokePattern)Find(root, "Save", ControlType.Button).GetCurrentPattern(InvokePattern.Pattern)).Invoke();
        Expect("AutomationElementIdentifiers.NameProperty 1 saved");
        ((TogglePattern)Find(root, "Wrap", ControlType.CheckBox).GetCurrentPattern(TogglePattern.Pattern)).Toggle();
        Expect("TogglePatternIdentifiers.ToggleStateProperty Wrap");
        ((ValuePattern)Find(root, "Name", ControlType.Edit).GetCurrentPattern(ValuePattern.Pattern)).SetValue("Gr\u00fc\u00dfe");
        Expect("ValuePatternIdentifiers.ValueProperty Name");
        ((RangeValuePattern)Find(root, "Level", ControlType.Slider).GetCurrentPattern(RangeValuePattern.Pattern)).SetValue(7);
        Expect("RangeValuePatternIdentifiers.ValueProperty Level");
        ((SelectionItemPattern)Find(root, "Row b", ControlType.ListItem).GetCurrentPattern(SelectionItemPattern.Pattern)).Select();
        Expect("selected Row b");
        ((ExpandCollapsePattern)Find(root, "More", ControlType.Button).GetCurrentPattern(ExpandCollapsePattern.Pattern)).Expand();
        Expect("structure Form");
        try {
            ((InvokePattern)Find(root, "Never", ControlType.Button).GetCurrentPattern(InvokePattern.Pattern)).Invoke();
            Console.WriteLine("a disabled button was pressed");
        } catch (ElementNotEnabledException) { Console.WriteLine("refused"); }
        Console.WriteLine("done");
    }
}
