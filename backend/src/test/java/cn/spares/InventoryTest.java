package cn.spares;

import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;

class InventoryTest {
    @Test void countIsAbsolute() {
        assertEquals(-1,Inventory.change("COUNT",10,9));
        assertEquals(0,Inventory.change("COUNT",9,9));
        assertEquals(1,Inventory.change("COUNT",8,9));
        assertEquals(-8,Inventory.change("COUNT",8,0));
    }
    @Test void stockBounds() {
        assertEquals(-12,Inventory.change("OUT",12,12));
        assertEquals(8,Inventory.change("IN",9,8));
        assertEquals(409,assertThrows(Inventory.Problem.class,()->Inventory.change("OUT",10,11)).status);
        assertThrows(Inventory.Problem.class,()->Inventory.change("IN",999999,1));
    }
    @Test void rejectBadInput() {
        for (String kind : new String[]{"IN","OUT","COUNT","X"}) {
            assertThrows(Inventory.Problem.class,()->Inventory.change(kind,0,-1));
            assertThrows(Inventory.Problem.class,()->Inventory.change(kind,0,null));
        }
        assertThrows(Inventory.Problem.class,()->Inventory.change("OUT",6,0));
        assertThrows(Inventory.Problem.class,()->Inventory.change("X",0,1));
    }
}
