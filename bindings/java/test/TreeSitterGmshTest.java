import io.github.treesitter.jtreesitter.Language;
import io.github.treesitter.jtreesitter.gmsh.TreeSitterGmsh;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;

public class TreeSitterGmshTest {
    @Test
    public void testCanLoadLanguage() {
        assertDoesNotThrow(() -> new Language(TreeSitterGmsh.language()));
    }
}
