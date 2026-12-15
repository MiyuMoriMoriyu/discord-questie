using System;
using System.Diagnostics;
using System.Threading;

class Stub
{
    static void Main()
    {
        string game = Environment.GetEnvironmentVariable("QUEST_GAME") ?? "the game";
        Console.Title = "Quest: " + game;
        Console.WriteLine();
        Console.ForegroundColor = ConsoleColor.Gray;
        Console.WriteLine("  Pretending to be " + game + ".");
        Console.ForegroundColor = ConsoleColor.DarkGray;
        Console.WriteLine("  Check Discord shows you playing it and the quest bar moving.");
        Console.WriteLine("  Keep this window open until the quest is done, then close it.");
        Console.WriteLine();
        Console.ForegroundColor = ConsoleColor.White;
        Stopwatch timer = Stopwatch.StartNew();
        while (true)
        {
            TimeSpan t = timer.Elapsed;
            Console.Write("\r  Running for " + ((int)t.TotalMinutes).ToString("00") + ":" + t.Seconds.ToString("00") + "   ");
            Thread.Sleep(1000);
        }
    }
}
