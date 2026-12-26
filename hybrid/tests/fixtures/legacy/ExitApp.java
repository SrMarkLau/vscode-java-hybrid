package demo;
public class ExitApp {
    public static int twice(int n) { return n*2; }
    public static void main(String[] args) {
        int answer = twice(21);
        System.out.println("HYBRID " + answer + " JVM " + System.getProperty("java.version"));
        Runtime.getRuntime().addShutdownHook(new Thread() {
            public void run() {
                System.out.println("HOOK COMPLETE");
            }
        });
        System.exit(17);
    }
}
